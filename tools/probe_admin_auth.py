"""Authenticated probe of the admin backend: logs in and checks every page.

Usage: python tools/probe_admin_auth.py [base_url]
"""
import os
import re
import sys
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899").rstrip("/")
ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:  # noqa: BLE001
    pass

PASSWORD = os.getenv("ADMIN_WEB_PASSWORD", "")
PAGES = ["/", "/users", "/verifications", "/docs", "/schools", "/templates",
         "/template-library", "/requests", "/photos", "/keys", "/logs"]

jar = CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-Agent", "probe/1.0")]


def get(path):
    with opener.open(BASE + path, timeout=15) as r:
        return r.status, r.read().decode("utf-8", "ignore"), r.geturl()


def post(path, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(BASE + path, data=body, method="POST")
    with opener.open(req, timeout=15) as r:
        return r.status, r.read().decode("utf-8", "ignore"), r.geturl()


def token_from(html):
    m = re.search(r'name=["\']csrf["\']\s+value=["\']([^"\']+)', html)
    return m.group(1) if m else ""


def title_of(html):
    m = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    return m.group(1).strip() if m else "?"


def main():
    if not PASSWORD:
        print("ADMIN_WEB_PASSWORD missing from .env")
        return 2
    status, html, _ = get("/login")
    csrf = token_from(html)
    print(f"  GET  /login              {status}  csrf={'yes' if csrf else 'no'}")
    status, html, url = post("/login", {"password": PASSWORD, "csrf": csrf})
    ok = "/login" not in url
    print(f"  POST /login              {status}  -> {urllib.parse.urlparse(url).path}  "
          f"{'AUTHENTICATED' if ok else 'STILL ON LOGIN PAGE'}")
    if not ok:
        return 1
    failures = 0
    for path in PAGES:
        try:
            status, html, _ = get(path)
            marker = ""
            if path == "/template-library":
                marker = f"schools={html.count('ulib-school')} seals={html.count('/static/generated/seals/')}"
            elif path == "/":
                nums = re.findall(r'class="card-value">\s*([^<]+)<', html)
                marker = f"cards={nums}"
            print(f"  GET  {path:<20} {status}  {len(html):>7,} bytes  {title_of(html)[:26]:<26} {marker}")
            if status != 200:
                failures += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  GET  {path:<20} FAIL {type(exc).__name__}: {exc}")
            failures += 1
    print(f"  -> {len(PAGES) - failures}/{len(PAGES)} pages OK")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
