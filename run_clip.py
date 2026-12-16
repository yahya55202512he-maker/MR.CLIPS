import os
import sys
import time
import glob
import shutil
import subprocess
import requests

url = sys.argv[1].strip()
base = "http://127.0.0.1:8000"

# 1. كان الرابط متاع Google Drive، نهبطو الفيديو للسيرفر أولاً
if "https://google.com" in url or "https://google.com" in url:
    print("Downloading video from Google Drive...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gdown"], check=True)
    subprocess.run(["gdown", "--fuzzy", url, "-O", "input_video.mp4"], check=True)
    with open("input_video.mp4", "rb") as f:
        r = requests.post(
            f"{base}/api/process",
            files={"file": ("input_video.mp4", f, "video/mp4")},
            data={"acknowledged": "true", "captions": "true", "auto_hook": "true"},
        )
else:
    print("Sending direct URL to /api/process:", url)
    r = requests.post(
        f"{base}/api/process",
        files={
            "url": (None, url),
            "acknowledged": (None, "true"),
            "captions": (None, "true"),
            "auto_hook": (None, "true"),
        },
    )

print("Server reply:", r.status_code, r.text)
if r.status_code not in (200, 201, 202):
    sys.exit(1)

job = r.json()
job_id = job.get("id") or job.get("job_id")
print("Job ID:", job_id)

# 2. نتابعو حالة القص من /api/status/{job_id}
for i in range(180):
    time.sleep(10)
    st_res = requests.get(f"{base}/api/status/{job_id}")
    if st_res.status_code != 200:
        continue
    st = st_res.json()
    status = st.get("status") or st.get("state")
    progress = st.get("progress", "")
    print(f"[{i*10}s] Status: {status} {progress}")
    if status in ("completed", "done", "finished", "success"):
        break
    if status in ("failed", "error"):
        print("Failed:", st)
        sys.exit(1)

# 3. نلمّو الفيديوهات المقصوصة الحقيقية
os.makedirs("output", exist_ok=True)
for f in glob.glob("**/*.mp4", recursive=True):
    if "demo" not in f and "output/" not in f and "input_video.mp4" not in f:
        shutil.copy(f, "output/")
        print("Saved real clip:", f)
