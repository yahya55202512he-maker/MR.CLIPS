import os
import sys
import time
import glob
import shutil
import random
import subprocess
import requests

base = "http://127.0.0.1:8000"

STREAMERS = [
    ("Kai Cenat", "twitch", "kaicenat"),
    ("PlaqueBoyMax", "twitch", "plaqueboymax"),
    ("CaseOh", "twitch", "caseoh_"),
    ("Jynxzi", "twitch", "jynxzi"),
    ("JasonTheWeen", "twitch", "jasontheween"),
    ("IShowSpeed", "youtube", "@IShowSpeed"),
]

random.shuffle(STREAMERS)

def get_latest_vod(channel_url, name):
    print(f"Searching latest stream for {name}...")
    try:
        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--playlist-end", "3",
            "--print", "%(live_status)s|%(webpage_url)s|%(url)s|%(title)s",
            channel_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        for line in res.stdout.strip().splitlines():
            parts = line.split("|", 3)
            if len(parts) >= 3:
                status, u1, u2 = parts[0], parts[1], parts[2]
                title = parts[3] if len(parts) > 3 else ""
                vid_url = u1 if u1.startswith("http") else u2
                if status != "is_live" and vid_url.startswith("http"):
                    print(f"Found {name} VOD: {title} -> {vid_url}")
                    return vid_url
    except Exception as e:
        print(f"Search error for {name}: {e}")
    return None

def process_video(video_url):
    if not video_url:
        return False
    print(f"Sending to OpenShorts: {video_url}")
    r = requests.post(
        f"{base}/api/process",
        files={
            "url": (None, video_url),
            "acknowledged": (None, "true"),
            "captions": (None, "true"),
            "auto_hook": (None, "true"),
            "source_start": (None, "600"),
            "source_end": (None, "1500"),
        },
    )
    print("Server reply:", r.status_code, r.text)
    if r.status_code not in (200, 201, 202):
        return False

    job_id = r.json().get("job_id")
    if not job_id:
        return False

    for i in range(180):
        time.sleep(10)
        st_res = requests.get(f"{base}/api/status/{job_id}")
        if st_res.status_code != 200:
            continue
        st = st_res.json()
        status = st.get("status")
        print(f"[{i*10}s] Status: {status}")
        if status in ("completed", "done", "finished"):
            return True
        if status in ("failed", "error"):
            print("Failed reason:", st.get("logs", [])[-3:])
            return False
    return False

success = False
for name, platform, handle in STREAMERS:
    if platform == "twitch":
        ch_url = "https://" + "www.twitch.tv/" + handle + "/videos?filter=archives"
    else:
        ch_url = "https://" + "https://youtube.com" + handle + "/streams"
    print(f"--- Trying Streamer: {name} ({ch_url}) ---")
    vod_url = get_latest_vod(ch_url, name)
    if process_video(vod_url):
        print(f"Success! Clipped from {name}")
        success = True
        break

if not success:
    print("Could not clip from any streamer in this run.")
    sys.exit(1)

os.makedirs("output", exist_ok=True)
for f in glob.glob("**/*.mp4", recursive=True):
    if "demo" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        print("Saved viral clip:", f)
