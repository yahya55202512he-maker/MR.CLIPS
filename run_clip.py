import os
import sys
import time
import glob
import shutil
import random
import zipfile
import subprocess
import requests

base = "http://127.0.0.1:8000"
os.makedirs("output", exist_ok=True)

def log(msg):
    print(msg, flush=True)
    with open("output/debug_log.txt", "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")

STREAMERS = [
    ("Kai Cenat", "kaicenat"),
    ("CaseOh", "caseoh_"),
    ("Agent00", "agent00"),
    ("xQc", "xqc"),
    ("Jynxzi", "jynxzi"),
    ("PlaqueBoyMax", "plaqueboymax"),
]
random.shuffle(STREAMERS)

def get_top_viral_clips(handle, name):
    clips_url = "https://" + "www.twitch.tv/" + handle + "/clips?filter=clips&range=7d"
    log(f"Searching top viral clips for {name}: {clips_url}")
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-end", "10",
        "--print", "%(duration)s|%(webpage_url)s|%(url)s|%(title)s",
        clips_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    candidates = []
    for line in res.stdout.strip().splitlines():
        parts = line.split("|", 3)
        if len(parts) >= 3:
            dur_str, u1, u2 = parts[0], parts[1], parts[2]
            title = parts[3] if len(parts) > 3 else ""
            vid_url = u1 if u1.startswith("http") else u2
            try:
                dur = float(dur_str)
            except Exception:
                dur = 30.0
            if 20 <= dur <= 65 and vid_url.startswith("http"):
                candidates.append((vid_url, title, dur))
    if len(candidates) >= 2:
        chosen = random.sample(candidates[:5], 2)
        log(f"Picked 2 top clips for {name}: {[c[1] for c in chosen]}")
        return [c[0] for c in chosen]
    return []

def download_and_merge_clips(clip_urls):
    for f in ["c1.mp4", "c2.mp4", "chunk.mp4", "list.txt"]:
        if os.path.exists(f):
            os.remove(f)
    for idx, url in enumerate(clip_urls, 1):
        out_name = f"c{idx}.mp4"
        subprocess.run(
            ["yt-dlp", "-f", "bestvideo[height<=1080]+bestaudio/best", "--merge-output-format", "mp4", "-o", out_name, url],
            capture_output=True, text=True, timeout=180
        )
        if not os.path.exists(out_name) or os.path.getsize(out_name) < 50000:
            return False

    # نلصقو الكليبين مع بعضهم باش يولي الطول أكثر من 50 ثانية ويقبلو OpenShorts طول
    subprocess.run(
        'ffmpeg -y -i c1.mp4 -i c2.mp4 -filter_complex "[0:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30[v0];[1:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30[v1];[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[outv][outa]" -map "[outv]" -map "[outa]" -c:v libx264 -preset fast -c:a aac chunk.mp4',
        shell=True, capture_output=True, text=True
    )
    if os.path.exists("chunk.mp4") and os.path.getsize("chunk.mp4") > 100000:
        size_mb = os.path.getsize("chunk.mp4") / (1024 * 1024)
        log(f"Merged viral clips ready: {size_mb:.1f} MB")
        return True
    return False

def process_clip():
    with open("chunk.mp4", "rb") as f:
        r = requests.post(
            f"{base}/api/process",
            files={"file": ("chunk.mp4", f, "video/mp4")},
            data={
                "acknowledged": "true",
                "captions": "true",
                "auto_hook": "true",
                "target_clips": "2",
                "clip_min_seconds": "18",
                "clip_max_seconds": "45",
            },
        )
    log(f"Reply {r.status_code}: {r.text}")
    if r.status_code not in (200, 201, 202):
        return None
    job_id = r.json().get("job_id")
    for i in range(180):
        time.sleep(10)
        st = requests.get(f"{base}/api/status/{job_id}").json()
        status = st.get("status")
        log(f"[{i*10}s] {status}")
        if status in ("completed", "done", "finished"):
            return job_id
        if status in ("failed", "error"):
            log("FAILED LOGS: " + "\n".join(st.get("logs", [])[-8:]))
            return None
    return None

completed_job_id = None
for name, handle in STREAMERS:
    urls = get_top_viral_clips(handle, name)
    if urls and download_and_merge_clips(urls):
        completed_job_id = process_clip()
        if completed_job_id:
            break
    for f in ["c1.mp4", "c2.mp4", "chunk.mp4"]:
        if os.path.exists(f):
            os.remove(f)

if not completed_job_id:
    sys.exit(1)

dl = requests.get(f"{base}/api/jobs/{completed_job_id}/download-all")
if dl.status_code == 200 and len(dl.content) > 1000:
    with open("clips_bundle.zip", "wb") as zf:
        zf.write(dl.content)
    with zipfile.ZipFile("clips_bundle.zip", "r") as z:
        z.extractall("output")
    log("Extracted viral shorts into output/!")

for root_dir in [".", "/tmp"]:
    for f in glob.glob(f"{root_dir}/**/*.mp4", recursive=True):
        if "demo" not in f and "output/" not in f and f not in ("c1.mp4", "c2.mp4", "chunk.mp4"):
            shutil.copy(f, "output/")
            log("Copied extra clip: " + f)
