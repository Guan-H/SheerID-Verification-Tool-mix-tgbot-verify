"""Startup health check: probes the admin web endpoints and the MySQL dependency.

Usage: python tools/healthcheck.py [base_url]
"""
import os
import socket
import sys
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899").rstrip("/")

# `/dashboard` 从来不是路由：概览页就是 `/`（admin_web/app.py:218 @app.route("/")）。
# 探测它必然 404，会让健康检查误报 6/7 —— 换成真实的受保护页。
ROUTES = ["/login", "/template-library", "/", "/users", "/docs", "/schools", "/logs"]


def probe(path):
    url = BASE + path
    req = urllib.request.Request(url, headers={"User-Agent": "healthcheck/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read()
            text = body.decode("utf-8", "ignore")
            title = "?"
            low = text.lower()
            if "<title>" in low:
                start = low.index("<title>") + 7
                end = low.index("</title>", start)
                title = text[start:end].strip()
            # waitress/Flask redirects to /login for protected pages
            final = r.geturl().replace(BASE, "") or "/"
            return f"{r.status}  {len(body):>7,} bytes  final={final:<18} title={title[:34]}"
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}  {e.reason}"
    except Exception as e:  # noqa: BLE001 - health check must not raise
        return f"{type(e).__name__}: {e}"


def check_mysql():
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = int(os.getenv("MYSQL_PORT", "3307"))
    s = socket.socket()
    s.settimeout(3.0)
    try:
        s.connect((host, port))
        return f"reachable on {host}:{port}"
    except Exception as e:  # noqa: BLE001
        return f"UNREACHABLE on {host}:{port} -> {type(e).__name__}"
    finally:
        s.close()


def main():
    print(f"== admin web @ {BASE} ==")
    ok = 0
    for path in ROUTES:
        line = probe(path)
        if line.startswith("200"):
            ok += 1
        print(f"  {path:<20} {line}")
    print(f"  -> {ok}/{len(ROUTES)} routes answered 200")
    print("== dependencies ==")
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:  # noqa: BLE001
        pass
    print(f"  mysql   {check_mysql()}")
    print(f"  BOT_TOKEN {'set' if os.getenv('BOT_TOKEN') else 'MISSING'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
