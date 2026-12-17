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

# أقوى ستريمرز الريأكشن والكاميرا الواضحة
STREAMERS = [
    ("Kai Cenat", "kaicenat"),
    ("CaseOh", "caseoh_"),
    ("Agent00", "agent00"),
    ("xQc", "xqc"),
    ("Jynxzi", "jynxzi"),
    ("PlaqueBoyMax", "plaqueboymax"),
]
random.shuffle(STREAMERS)

def get_top_viral_clip(handle, name):
    # يجيب أكثر الكليبات مشاهدة وتفاعلاً في آخر 7 أيام (مضمون فيرال 100%)
    clips_url = "https://" + "www.twitch.tv/" + handle + "/clips?filter=clips&range=7d"
    log(f"Searching top viral clips for {name}: {clips_url}")
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-end", "8",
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
            # نختارو كليب طولو بين 20 و 60 ثانية
            if 20 <= dur <= 65 and vid_url.startswith("http"):
                candidates.append((vid_url, title, dur))
    if candidates:
        # نختارو عشوائياً واحد من أقوى 3 كليبات في الأسبوع
        chosen_url, chosen_title, chosen_dur = random.choice(candidates[:3])
        log(f"Found Top Viral Clip ({name} - {chosen_dur}s): {chosen_title} -> {chosen_url}")
        return chosen_url
    return None

def download_clip(clip_url):
    if os.path.exists("chunk.mp4"):
        os.remove("chunk.mp4")
    log("Downloading viral clip in HD...")
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[height<=1080]+bestaudio/best",
        "--merge-output-format", "mp4",
        "-o", "chunk.mp4",
        clip_url,
    ]
    subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if os.path.exists("chunk.mp4") and os.path.getsize("chunk.mp4") > 100000:
        size_mb = os.path.getsize("chunk.mp4") / (1024 * 1024)
        log(f"Clip downloaded: {size_mb:.1f} MB")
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
                "target_clips": "1",
                "clip_min_seconds": "15",
                "clip_max_seconds": "58",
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
    clip_url = get_top_viral_clip(handle, name)
    if clip_url and download_clip(clip_url):
        completed_job_id = process_clip()
        if completed_job_id:
            break
    if os.path.exists("chunk.mp4"):
        os.remove("chunk.mp4")

if not completed_job_id:
    sys.exit(1)

dl = requests.get(f"{base}/api/jobs/{completed_job_id}/download-all")
if dl.status_code == 200 and len(dl.content) > 1000:
    with open("clips_bundle.zip", "wb") as zf:
        zf.write(dl.content)
    with zipfile.ZipFile("clips_bundle.zip", "r") as z:
        z.extractall("output")
    log("Extracted viral short into output/!")

for root_dir in [".", "/tmp"]:
    for f in glob.glob(f"{root_dir}/**/*.mp4", recursive=True):
        if "demo" not in f and "output/" not in f and "chunk.mp4" not in f:
            shutil.copy(f, "output/")
            log("Copied extra clip: " + f)
