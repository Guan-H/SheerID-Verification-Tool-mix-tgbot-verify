import sys, json
from pathlib import Path
sys.path.insert(0, '.')
import requests
env = dict()
for line in Path('.env').read_text(encoding='utf-8').splitlines():
    if '=' in line and not line.strip().startswith('#'):
        k, v = line.split('=', 1); env[k.strip()] = v.strip().strip('"').strip("'")
proxy = env.get('SHEERID_PROXY', '')
px = {'http': proxy, 'https': proxy}
for label, p in (('direct', None), ('proxy', px)):
    try:
        r = requests.get('https://ipinfo.io/json', proxies=p, timeout=20)
        d = r.json()
        print(f"[{label}] ip={d.get('ip')} country={d.get('country')} region={d.get('region')} city={d.get('city')} org={d.get('org')}")
    except Exception as e:
        print(f"[{label}] FAIL {type(e).__name__}: {e}")
