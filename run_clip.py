import os
import sys
import time
import glob
import shutil
import requests

url = sys.argv[1]
base = "http://127.0.0.1:8000"
print("Sending video:", url)

# 1. نلوجو على الرابط الصحيح من السيرفر أوتوماتيكياً
spec = requests.get(f"{base}/openapi.json").json()
paths = list(spec.get("paths", {}).keys())
print("Available endpoints:", paths)

# 2. نجربو الروابط اللي تقبل رابط يوتيوب
candidates = [p for p in paths if "clip" in p or "process" in p or "generate" in p or "job" in p or "video" in p or "youtube" in p]
candidates = candidates + ["/process", "/api/process", "/clip", "/api/clip", "/generate", "/api/generate"]

r = None
for ep in dict.fromkeys(candidates):
    if "POST" not in [m.upper() for m in spec.get("paths", {}).get(ep, {}).keys()]:
        continue
    for payload in ({"url": url}, {"youtube_url": url}, {"video_url": url}):
        res = requests.post(f"{base}{ep}", json=payload)
        if res.status_code in (200, 201, 202):
            r = res
            print(f"Success on {ep}:", res.status_code, res.text[:300])
            break
        res_form = requests.post(f"{base}{ep}", data=payload)
        if res_form.status_code in (200, 201, 202):
            r = res_form
            print(f"Success (form) on {ep}:", res_form.status_code, res_form.text[:300])
            break
    if r is not None:
        break

if r is None:
    print("Could not match endpoint automatically. Endpoints list:", paths)
    sys.exit(1)

job = r.json()
job_id = job.get("id") or job.get("job_id")
print("Job ID:", job_id)

# 3. نستناو لين يكمل القص
status_paths = [p for p in paths if "{job_id}" in p or "{id}" in p]
for i in range(180):
    time.sleep(10)
    st = None
    for sp in status_paths + [f"/api/jobs/{job_id}", f"/jobs/{job_id}", f"/status/{job_id}", f"/api/status/{job_id}"]:
        target = sp.replace("{job_id}", str(job_id)).replace("{id}", str(job_id))
        st_res = requests.get(f"{base}{target}")
        if st_res.status_code == 200:
            st = st_res.json()
            break
    if not st:
        continue
    status = st.get("status") or st.get("state")
    print(f"[{i*10}s] Status:", status)
    if status in ("completed", "done", "finished", "success"):
        break
    if status in ("failed", "error"):
        print("Failed:", st)
        sys.exit(1)

os.makedirs("output", exist_ok=True)
for f in glob.glob("**/*.mp4", recursive=True):
    if "demo-openshorts" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        print("Copied clip:", f)
