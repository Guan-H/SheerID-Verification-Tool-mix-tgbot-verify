"""用 IMAP 读 Gmail，抓 SheerID 的确认邮件与确认链接。

用法：
    python tools/read_gmail.py                # 读最近 5 封 SheerID 邮件并打印
    python tools/read_gmail.py --wait 300     # 轮询最多 300 秒等新邮件
    python tools/read_gmail.py --open-link    # 抓到确认链接后直接用浏览器打开

凭据来自 .env：GMAIL_USER / GMAIL_APP_PASSWORD（应用专用密码，非账号密码）。
"""
import argparse
import email
import imaplib
import json
import os
import re
import sys
import time
from datetime import datetime
from email.header import decode_header, make_header
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
OUT = BASE / "one-verify-tool" / "test_output" / "sheerid"


def load_env() -> None:
    path = BASE / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _decode(value) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def _body_text(msg) -> str:
    """取 text/plain 优先，退化到 text/html 去标签。"""
    plain, html = "", ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp.lower():
                continue
            try:
                payload = part.get_payload(decode=True) or b""
            except Exception:
                continue
            charset = part.get_content_charset() or "utf-8"
            try:
                text = payload.decode(charset, errors="replace")
            except Exception:
                text = payload.decode("utf-8", errors="replace")
            if ctype == "text/plain":
                plain += text + "\n"
            elif ctype == "text/html":
                html += text + "\n"
    else:
        try:
            payload = msg.get_payload(decode=True) or b""
        except Exception:
            payload = b""
        charset = msg.get_content_charset() or "utf-8"
        text = payload.decode(charset, errors="replace")
        if msg.get_content_type() == "text/html":
            html = text
        else:
            plain = text
    body = plain.strip() or html
    if not plain and html:
        body = re.sub(r"<script.*?</script>", " ", body, flags=re.S | re.I)
        body = re.sub(r"<style.*?</style>", " ", body, flags=re.S | re.I)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.sub(r"&nbsp;?", " ", body)
        body = re.sub(r"&amp;", "&", body)
        body = re.sub(r"[ \t]{2,}", " ", body)
    return body


def fetch(limit: int = 5, only_from_sheerid: bool = True):
    user = os.environ.get("GMAIL_USER", "")
    pwd = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not user or not pwd:
        raise SystemExit("!! .env 缺少 GMAIL_USER / GMAIL_APP_PASSWORD")
    conn = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    conn.login(user, pwd)
    conn.select("INBOX")
    crit = '(FROM "sheerid")' if only_from_sheerid else "ALL"
    ok, data = conn.search(None, crit)
    ids = (data[0].split() if data and data[0] else [])[-limit:]
    out = []
    for mid in reversed(ids):
        ok, raw = conn.fetch(mid, "(RFC822)")
        if not ok or not raw or not raw[0]:
            continue
        msg = email.message_from_bytes(raw[0][1])
        body = _body_text(msg)
        links = re.findall(r"https?://[^\s\"'<>)]+", body)
        links += re.findall(r"https?://[^\s\"'<>)]+", str(msg.get("Subject") or ""))
        sheerid_links = [l for l in links if "sheerid.com" in l]
        out.append({
            "uid": mid.decode(),
            "date": str(msg.get("Date")),
            "from": _decode(msg.get("From")),
            "subject": _decode(msg.get("Subject")),
            "links": sheerid_links,
            "body": body[:2500],
        })
    conn.logout()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait", type=float, default=0.0, help="最多轮询多少秒等新邮件")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--interval", type=float, default=10.0)
    ap.add_argument("--open-link", action="store_true")
    ap.add_argument("--dump", default="gmail_latest.json")
    args = ap.parse_args()
    load_env()

    deadline = time.time() + max(0.0, args.wait)
    mails = []
    while True:
        mails = fetch(limit=args.limit)
        if mails and (not args.wait or mails[0].get("links")):
            break
        if time.time() >= deadline:
            break
        print(f"... 等新邮件 {args.interval:.0f}s")
        time.sleep(args.interval)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / args.dump).write_text(json.dumps(mails, ensure_ascii=False, indent=2),
                                 encoding="utf-8")

    if not mails:
        print("!! 没有收到 SheerID 邮件")
        return 1

    for m in mails:
        print("=" * 72)
        print(f"date    : {m['date']}")
        print(f"from    : {m['from']}")
        print(f"subject : {m['subject']}")
        print(f"links   : {m['links']}")
        print(f"body    :\n{m['body'][:1200]}")
    print(f"\n邮件已存: {OUT / args.dump}")

    newest_links = mails[0]["links"]
    if args.open_link and newest_links:
        link = newest_links[0]
        print(f"\n打开确认链接: {link}")
        asyncio_open(link)
    return 0


def asyncio_open(link: str) -> None:
    import asyncio
    from onestudent.browser_flow import open_confirm_link  # noqa: WPS433

    asyncio.run(open_confirm_link(link))  # type: ignore[arg-type]


if __name__ == "__main__":
    sys.exit(main())
