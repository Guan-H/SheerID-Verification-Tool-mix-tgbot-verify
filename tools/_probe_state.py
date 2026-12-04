"""Probe SheerID verification state for a verificationId (read-only)."""
import json
import sys
import urllib.request
import urllib.error

VID = sys.argv[1] if len(sys.argv) > 1 else "6b0fd42b44c1951d3fc774b7"
URL = f"https://services.sheerid.com/rest/v2/verification/{VID}"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://services.sheerid.com",
    "Referer": f"https://services.sheerid.com/verify/67c8c14f5f17a83b745e3f82/?verificationId={VID}",
}

req = urllib.request.Request(URL, headers=headers)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "replace")
        print("HTTP", r.status)
        try:
            print(json.dumps(json.loads(body), indent=2, ensure_ascii=False)[:6000])
        except Exception:
            print(body[:3000])
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode("utf-8", "replace")[:3000])
except Exception as e:
    print("ERR", type(e).__name__, e)
