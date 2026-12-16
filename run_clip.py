import os
import sys
import time
import glob
import shutil
import random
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
    if res.stderr:
        log("yt-dlp stderr: " + res.stderr.strip()[-300:])
    for line in res.stdout.strip().splitlines():
        parts = line.split("|")
        if len(parts) >= 3 and parts[0] != "is_live":
            vid_url = parts[1] if parts[1].startswith("http") else parts[2]
            if vid_url.startswith("http"):
                log(f"Found {name}: {vid_url}")
                return vid_url
    return None

def process_video(video_url):
    if not video_url:
        return False
    r = requests.post(
        f"{base}/api/process",
        files={
            "url": (None, video_url),
            "acknowledged": (None, "true"),
            "captions": (None, "true"),
            "auto_hook": (None, "true"),
            "force_low_quality": (None, "true"),
            "source_start": (None, "300"),
            "source_end": (None, "900"),
        },
    )
    log(f"Reply {r.status_code}: {r.text}")
    if r.status_code not in (200, 201, 202):
        return False
    job_id = r.json().get("job_id")
    for i in range(180):
        time.sleep(10)
        st = requests.get(f"{base}/api/status/{job_id}").json()
        status = st.get("status")
        log(f"[{i*10}s] {status}")
        if status in ("completed", "done", "finished"):
            return True
        if status in ("failed", "error"):
            log("FAILED LOGS: " + "\n".join(st.get("logs", [])[-10:]))
            return False
    return False

success = False
for name, handle in STREAMERS:
    vod = get_latest_vod(handle, name)
    if process_video(vod):
        success = True
        break

for f in glob.glob("**/*.mp4", recursive=True):
    if "demo" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        log("Saved: " + f)

if not success:
    sys.exit(1)
