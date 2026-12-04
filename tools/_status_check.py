import json, sys, time
from pathlib import Path
sys.path.insert(0, '.')
import requests
p = Path('.env'); env = {}
for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
    if '=' in line and not line.strip().startswith('#'):
        k, v = line.split('=', 1); env[k.strip()] = v.strip().strip('"').strip("'")
vid = "6b0d412b2cbe4258e6ad0ea6"
url = f"https://services.sheerid.com/rest/v2/verification/{vid}"
for attempt in range(3):
    try:
        r = requests.get(url, timeout=20, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
        d = r.json()
        print(f"HTTP {r.status_code}")
        for k in ("currentStep","currentState","errorIds","rejectionReasons","maxReviewTime","estimatedReviewTime","updated","rewards","documents"):
            if k in d:
                v = d[k]
                if k == "documents" and v:
                    v = [{kk: vv for kk, vv in doc.items() if kk in ("documentId","status","mimeType","fileSize")} for doc in v]
                print(f"  {k:22} = {json.dumps(v, ensure_ascii=False)}")
        break
    except Exception as e:
        print(f"attempt {attempt+1} failed: {type(e).__name__}: {e}")
        time.sleep(5)
