import json, re, os, sys
from pathlib import Path
sys.path.insert(0, '.')
import requests

env = {}
for line in Path('.env').read_text(encoding='utf-8').splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k, v = line.split('=', 1)
    env[k.strip()] = v.strip().strip('"').strip("'")

URL = "https://services.sheerid.com/verify/67c8c14f5f17a83b745e3f82/?verificationId=6b0d412b2cbe4258e6ad0ea6&redirectUrl=https%3A%2F%2Fone.google.com"
vid = re.search(r'verificationId=([A-Za-z0-9_-]{8,64})', URL).group(1)
print("verificationId =", vid)

proxy = env.get("SHEERID_PROXY", "")
proxies = {"http": proxy, "https": proxy} if proxy else None
print("proxy          =", proxy or "(none)")

for label, px in (("direct", None), ("via-proxy", proxies)):
    if px is None and proxies is None and label == "via-proxy":
        continue
    try:
        r = requests.get(f"https://services.sheerid.com/rest/v2/verification/{vid}",
                         proxies=px, timeout=25,
                         headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        print(f"\n[{label}] HTTP {r.status_code}")
        try:
            d = r.json()
            keep = {k: d.get(k) for k in ("verificationId","currentStep","success","errors","organization","programId","submissionUrl","timestamp","country","locale","rewards")}
            print(json.dumps(keep, ensure_ascii=False, indent=2)[:1800])
        except Exception:
            print(r.text[:600])
    except Exception as e:
        print(f"\n[{label}] FAILED: {type(e).__name__}: {e}")
