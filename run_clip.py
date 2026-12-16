import os
import sys
import time
import glob
import shutil
import random
import subprocess
import requests

base = "http://127.0.0.1:8000"

# قائمة الستريمرز الكبار (YouTube Live + Twitch VODs)
STREAMERS = [
    ("IShowSpeed (YouTube)", "https://youtube.com"),
    ("Kai Cenat (Twitch)", "https://twitch.tv"),
    ("PlaqueBoyMax (Twitch)", "https://twitch.tv"),
    ("CaseOh (Twitch)", "https://twitch.tv"),
    ("Jynxzi (Twitch)", "https://twitch.tv"),
    ("Adin Ross / Kick & Twitch", "https://twitch.tv"),
]

# يخلّط القائمة عشوائياً في كل تشغيل باش كل مرة يختار ستريمر مختلف
random.shuffle(STREAMERS)

def get_latest_vod(channel_url, name):
    print(f"Searching latest stream for {name}...")
    try:
        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--playlist-end", "5",
            "--print", "%(live_status)s|%(url)s|%(title)s",
            channel_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        for line in res.stdout.strip().splitlines():
            parts = line.split("|", 2)
            if len(parts) >= 2:
                status, vid_url = parts[0], parts[1]
                title = parts[2] if len(parts) > 2 else ""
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
            "max_minutes": (None, "20"),  # يقصّ أول 20 دقيقة باش يكمّل فيسع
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
            print("Failed on this stream:", st.get("logs", [])[-2:])
            return False
    return False

# يمشي على الستريمرز بالترتيب العشوائي: أول واحد يلقاه ويقصّو بنجاح يقف ويعطيك كليباتو
success = False
for name, ch_url in STREAMERS:
    print(f"--- Trying Streamer: {name} ---")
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
