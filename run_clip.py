import os
import sys
import time
import glob
import shutil
import requests

url = sys.argv[1]
base = "http://127.0.0.1:8000"
print("Sending video to /api/process:", url)

# 1. نجيبو أسماء الحقول بالضبط من Schema متاع FastAPI
spec = requests.get(f"{base}/openapi.json").json()
schema = spec.get("components", {}).get("schemas", {}).get("Body_process_endpoint_api_process_post", {})
props = schema.get("properties", {})
print("Exact fields required:", list(props.keys()))

# نعبّيو كل الحقول المنطقية (boolean) بـ "true" وحقول الرابط بالـ URL
multipart_data = {}
for field_name, info in props.items():
    ftype = info.get("type", "")
    if "url" in field_name.lower() or "link" in field_name.lower():
        multipart_data[field_name] = (None, url)
    elif ftype == "boolean" or "confirm" in field_name.lower() or "right" in field_name.lower() or "own" in field_name.lower():
        multipart_data[field_name] = (None, "true")

# نبعثو الطلب بصيغة multipart/form-data
r = requests.post(f"{base}/api/process", files=multipart_data)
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
    if "demo" not in f and "output/" not in f:
        shutil.copy(f, "output/")
        print("Saved real clip:", f)
