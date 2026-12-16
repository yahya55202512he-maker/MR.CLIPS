import os
import sys
import time
import glob
import shutil
import requests

yt_url = sys.argv[1].strip() if len(sys.argv) > 1 else ""
stream_url = sys.argv[2].strip() if len(sys.argv) > 2 else ""
base = "http://127.0.0.1:8000"

def process_video(video_url):
    if not video_url:
        return False
    print(f"Trying URL: {video_url}")
    r = requests.post(
        f"{base}/api/process",
        files={
            "url": (None, video_url),
            "acknowledged": (None, "true"),
            "captions": (None, "true"),
            "auto_hook": (None, "true"),
            "max_minutes": (None, "20"),  # يقصّ أول 20 دقيقة من الستريم باش يكمّل فيسع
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
            print("Failed on this URL:", st.get("logs", [])[-2:])
            return False
    return False

# يجرّب يوتيوب أولاً، وكان ما سلكتش يحوّل طول للستريم (Twitch / Kick)
success = process_video(yt_url)
if not success and stream_url:
    print("YouTube failed/blocked -> Switching automatically to Stream URL...")
    success = process_video(stream_url)

if not success:
    sys.exit(1)

os.makedirs("output", exist_ok=True)
for f in glob.glob("**/*.mp4", recursive=True):
    if "demo" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        print("Saved clip:", f)
