"""通过 SOCKS5 代理读取 Gmail（本机 fake-ip + 代理，直连 IMAP 会 TLS EOF）。

用法:
    python tools/read_gmail_socks.py --limit 8
    python tools/read_gmail_socks.py --limit 3 --body
"""
import argparse
import email
import imaplib
import json
import os
import re
import sys
from email.header import decode_header, make_header
from pathlib import Path

import socks

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

PROXY_HOST = os.getenv("MAIL_PROXY_HOST", "127.0.0.1")
PROXY_PORT = int(os.getenv("MAIL_PROXY_PORT", "7897"))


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


class SocksIMAP4SSL(imaplib.IMAP4_SSL):
    """IMAP4_SSL + SOCKS5 隧道（proxy_rdns=False：本机 fake-ip 需由代理解析）。"""

    def _create_socket(self, timeout=None):
        raw = socks.create_connection(
            (self.host, self.port),
            timeout=timeout or 30,
            proxy_type=socks.SOCKS5,
            proxy_addr=PROXY_HOST,
            proxy_port=PROXY_PORT,
            proxy_rdns=False,
        )
        return self.ssl_context.wrap_socket(raw, server_hostname=self.host)


def _decode(value) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def _body_text(msg) -> str:
    plain, html = "", ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if "attachment" in str(part.get("Content-Disposition") or "").lower():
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


def _imap_settings() -> tuple[str, str, str]:
    """返回 (host, user, password)。

    优先级：后台页面保存的邮箱（data/mailboxes.json，可用 MAILBOX_ID/MAILBOX_EMAIL
    指定某一个）→ IDENTITY_IMAP_* → .env 的 GMAIL_*。
    这样在后台加过邮箱后，就不用再改 .env。
    """
    import json
    from pathlib import Path

    box_file = Path(__file__).resolve().parent.parent / "data" / "mailboxes.json"
    if box_file.exists():
        try:
            rows = json.loads(box_file.read_text("utf-8"))
        except Exception:  # noqa: BLE001
            rows = []
        want_id = (os.environ.get("MAILBOX_ID") or "").strip()
        want_email = (os.environ.get("MAILBOX_EMAIL") or "").strip().lower()
        chosen = None
        for r in rows if isinstance(rows, list) else []:
            if want_id and r.get("id") != want_id:
                continue
            if want_email and (r.get("email", "").lower() != want_email):
                continue
            chosen = r
            break
        if chosen and chosen.get("username") and chosen.get("password"):
            return (chosen.get("host") or "imap.gmail.com",
                    chosen["username"], chosen["password"])

    i_user = (os.environ.get("IDENTITY_IMAP_USER") or "").strip()
    i_pwd = (os.environ.get("IDENTITY_IMAP_PASSWORD") or "").strip().replace(" ", "")
    if i_user and i_pwd:
        host = (os.environ.get("IDENTITY_IMAP_HOST") or "").strip() or "imap.gmail.com"
        return host, i_user, i_pwd
    user = (os.environ.get("GMAIL_USER") or "").strip()
    pwd = (os.environ.get("GMAIL_APP_PASSWORD") or "").strip().replace(" ", "")
    if not user or not pwd:
        raise SystemExit(
            "!! 缺少邮箱凭证：在后台「验证接口工具 → 收信邮箱」添加一个邮箱，"
            "或设置 IDENTITY_IMAP_USER/IDENTITY_IMAP_PASSWORD(+IDENTITY_IMAP_HOST)，"
            "或 GMAIL_USER/GMAIL_APP_PASSWORD"
        )
    return "imap.gmail.com", user, pwd


def fetch(limit: int = 8):
    host, user, pwd = _imap_settings()
    conn = SocksIMAP4SSL(host, 993)
    conn.login(user, pwd)
    conn.select("INBOX")
    ok, data = conn.search(None, '(FROM "sheerid")')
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
        sheer = [l for l in links if "sheerid" in l]
        out.append({
            "uid": mid.decode(),
            "date": str(msg.get("Date")),
            "from": _decode(msg.get("From")),
            "to": _decode(msg.get("To")),
            "subject": _decode(msg.get("Subject")),
            "links": sheer,
            "body": body,
        })
    conn.logout()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--body", action="store_true")
    ap.add_argument("--dump", default="gmail_socks_latest.json")
    args = ap.parse_args()
    load_env()
    mails = fetch(limit=args.limit)
    out = BASE / "one-verify-tool" / "test_output" / "sheerid"
    out.mkdir(parents=True, exist_ok=True)
    (out / args.dump).write_text(json.dumps(mails, ensure_ascii=False, indent=2),
                                 encoding="utf-8")
    for m in mails:
        print("=" * 78)
        print("date    :", m["date"])
        print("to      :", m["to"])
        print("subject :", m["subject"])
        print("links   :", m["links"])
        if args.body:
            print("body    :\n", m["body"][:1600])
    print(f"\n共 {len(mails)} 封，已存 {out / args.dump}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
