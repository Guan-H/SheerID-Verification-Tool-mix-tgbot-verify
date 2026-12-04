import json, sys, time
from pathlib import Path
sys.path.insert(0, '.')
import requests

env = {}
for line in Path('.env').read_text(encoding='utf-8', errors='replace').splitlines():
    if '=' in line and not line.strip().startswith('#'):
        k, v = line.split('=', 1); env[k.strip()] = v.strip().strip('"').strip("'")

vid = "6b0d412b2cbe4258e6ad0ea6"
url = f"https://services.sheerid.com/rest/v2/verification/{vid}"
last = None
for i in range(18):
    try:
        r = requests.get(url, timeout=25, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
        d = r.json()
        step = d.get("currentStep"); state = d.get("currentState")
        rej = d.get("rejectionReasons")
        err = d.get("errorIds")
        line = f"[{i:02d}] {time.strftime('%H:%M:%S')} step={step} state={state} errors={err} reject={rej}"
        if line[4:] != (last or "")[4:]:
            print(line, flush=True)
        last = line
        if step in ("success", "error", "reward", "complete"):
            print("\n=== 终态 ===")
            print(json.dumps(d, ensure_ascii=False, indent=2)[:2000])
            break
        if rej:
            print("\n=== 被拒 ===")
            print(json.dumps(d, ensure_ascii=False, indent=2)[:1500])
            break
    except Exception as e:
        print(f"[{i:02d}] net {type(e).__name__}: {e}", flush=True)
    time.sleep(15)
print("\nfinal step:", (d or {}).get("currentStep") if 'd' in dir() else "?")
