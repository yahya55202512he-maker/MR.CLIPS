import os
import sys
import time
import glob
import shutil
import requests

url = sys.argv[1]
base = "http://127.0.0.1:8000"
print("Sending video:", url)

r = requests.post(f"{base}/api/jobs", json={"url": url})
if r.status_code not in (200, 201, 202):
    r = requests.post(f"{base}/jobs", json={"url": url})

print("Server reply:", r.status_code, r.text)
if r.status_code not in (200, 201, 202):
    sys.exit(1)

job = r.json()
job_id = job.get("id") or job.get("job_id")

for i in range(180):
    time.sleep(10)
    st_res = requests.get(f"{base}/api/jobs/{job_id}")
    if st_res.status_code != 200:
        st_res = requests.get(f"{base}/jobs/{job_id}")
    st = st_res.json()
    status = st.get("status")
    print(f"[{i*10}s] Status:", status)
    if status in ("completed", "done", "finished"):
        break
    if status in ("failed", "error"):
        print("Failed:", st)
        sys.exit(1)

os.makedirs("output", exist_ok=True)
for f in glob.glob("**/*.mp4", recursive=True):
    if "demo-openshorts" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        print("Copied clip:", f)
