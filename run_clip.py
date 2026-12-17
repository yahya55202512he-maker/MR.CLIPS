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
    ("PlaqueBoyMax", "plaqueboymax"),
    ("CaseOh", "caseoh_"),
    ("Jynxzi", "jynxzi"),
    ("JasonTheWeen", "jasontheween"),
]
random.shuffle(STREAMERS)

def get_latest_vod(handle, name):
    channel_url = "https://" + "www.twitch.tv/" + handle + "/videos?filter=archives"
    log(f"Searching: {channel_url}")
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--playlist-end", "3",
        "--print", "%(live_status)s|%(webpage_url)s|%(url)s",
        channel_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    for line in res.stdout.strip().splitlines():
        parts = line.split("|")
        if len(parts) >= 3 and parts[0] != "is_live":
            vid_url = parts[1] if parts[1].startswith("http") else parts[2]
            if vid_url.startswith("http"):
                log(f"Found {name}: {vid_url}")
                return vid_url
    return None

def download_action_chunk(video_url):
    if os.path.exists("chunk.mp4"):
        os.remove("chunk.mp4")
    # نختارو 10 دقائق عشوائية من نصّ الستريم (بين الدقيقة 45 و 140) وين تبدا اللقطات القوية
    start_min = random.randint(45, 140)
    end_min = start_min + 10
    start_str = f"{start_min // 60:02d}:{start_min % 60:02d}:00"
    end_str = f"{end_min // 60:02d}:{end_min % 60:02d}:00"
    log(f"Downloading 10-min peak section ({start_str} -> {end_str})...")
    cmd = [
        "yt-dlp",
        "--download-sections", f"*{start_str}-{end_str}",
        "-f", "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
        "--merge-output-format", "mp4",
        "-o", "chunk.mp4",
        video_url,
    ]
    subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    if os.path.exists("chunk.mp4") and os.path.getsize("chunk.mp4") > 100000:
        size_mb = os.path.getsize("chunk.mp4") / (1024 * 1024)
        log(f"Chunk downloaded: {size_mb:.1f} MB")
        return True
    return False

def process_chunk():
    with open("chunk.mp4", "rb") as f:
        r = requests.post(
            f"{base}/api/process",
            files={"file": ("chunk.mp4", f, "video/mp4")},
            data={
                "acknowledged": "true",
                "captions": "true",
                "auto_hook": "true",
                "layouts": "SCREENCAST",
                "target_clips": "2",
                "clip_min_seconds": "20",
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
    vod = get_latest_vod(handle, name)
    if vod and download_action_chunk(vod):
        completed_job_id = process_chunk()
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
    log("Extracted clips into output/!")

for root_dir in [".", "/tmp"]:
    for f in glob.glob(f"{root_dir}/**/*.mp4", recursive=True):
        if "demo" not in f and "output/" not in f and "chunk.mp4" not in f:
            shutil.copy(f, "output/")
            log("Copied extra clip: " + f)
