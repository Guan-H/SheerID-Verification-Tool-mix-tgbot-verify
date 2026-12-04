"""后台自管的收信邮箱（阿里企业邮箱 / Gmail）。

用途：验证接口工具里手动提交身份后，确认信会发到所填邮箱；本模块负责
保存邮箱账号、测试 IMAP 能否登录并读信，不再依赖 .env 的 GMAIL_*。

存储：data/mailboxes.json（明文密码，仅本机后台进程可读；文件权限收紧到 600）。
"""
from __future__ import annotations

import imaplib
import json
import os
import re
import secrets
import ssl
import threading
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MAILBOX_FILE = BASE_DIR / "data" / "mailboxes.json"
_LOCK = threading.Lock()
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# 预置服务商：host 固定，用户只需填邮箱 + 客户端授权码
PROVIDERS = {
    "aliyun": {
        "label": "阿里企业邮箱（imap.qiye.aliyun.com）",
        "host": "imap.qiye.aliyun.com",
        "port": 993,
    },
    "gmail": {
        "label": "Gmail / Gemini（imap.gmail.com）",
        "host": "imap.gmail.com",
        "port": 993,
    },
    "custom": {
        "label": "自定义 IMAP（自己填服务器）",
        "host": "",
        "port": 993,
    },
}


def _load() -> list[dict]:
    if not MAILBOX_FILE.exists():
        return []
    try:
        data = json.loads(MAILBOX_FILE.read_text("utf-8"))
    except Exception:  # noqa: BLE001
        return []
    return data if isinstance(data, list) else []


def _save(rows: list[dict]) -> None:
    MAILBOX_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = MAILBOX_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), "utf-8")
    os.replace(tmp, MAILBOX_FILE)
    try:
        os.chmod(MAILBOX_FILE, 0o600)
    except Exception:  # noqa: BLE001
        pass


def public_list() -> list[dict]:
    """给页面下拉框用：绝不返回密码。"""
    return [
        {
            "id": r.get("id", ""),
            "label": r.get("label") or r.get("email", ""),
            "email": r.get("email", ""),
            "provider": r.get("provider", "custom"),
            "host": r.get("host", ""),
            "username": r.get("username", ""),
        }
        for r in _load()
    ]


def get(row_id: str) -> dict | None:
    for r in _load():
        if r.get("id") == row_id:
            return r
    return None


def remove(row_id: str) -> bool:
    with _LOCK:
        rows = _load()
        keep = [r for r in rows if r.get("id") != row_id]
        if len(keep) == len(rows):
            return False
        _save(keep)
        return True


def _imap_connect(host: str, port: int, timeout: int = 15):
    """有 SHEERID_PROXY 时先走 SOCKS5（Gmail 在本机是 fake-ip，直连会挂），再退回直连。"""
    ctx = ssl.create_default_context()
    proxy = (os.getenv("SHEERID_PROXY") or "").strip()
    m = re.match(r"^socks5h?://([^:]+):(\d+)$", proxy)

    def _direct():
        return imaplib.IMAP4_SSL(host, port, ssl_context=ctx, timeout=timeout)

    def _socks():
        import socks  # PySocks

        sock = socks.create_connection(
            (host, port), timeout=timeout,
            proxy_type=socks.SOCKS5, proxy_addr=m.group(1), proxy_port=int(m.group(2)),
            proxy_rdns=False,
        )
        return imaplib.IMAP4_SSL(host, port, ssl_context=ctx, sock=sock)

    first, second = (_socks, _direct) if m else (_direct, _socks if m else None)
    try:
        return first(), ("socks5" if m else "direct")
    except Exception as exc:  # noqa: BLE001
        if second is None:
            raise
        try:
            return second(), ("direct" if m else "socks5")
        except Exception:  # noqa: BLE001
            raise exc


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return str(raw)


def test_connection(host: str, username: str, password: str, port: int = 993) -> dict:
    """登录并读最新一封的主题，验证「能收信」而不只是端口通。"""
    try:
        conn, route = _imap_connect(host, port)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"IMAP 连接失败：{type(exc).__name__}: {exc}"}
    try:
        conn.login(username, password)
        typ, data = conn.select("INBOX", readonly=True)
        count = 0
        if data and data[0]:
            try:
                count = int(data[0])
            except Exception:  # noqa: BLE001
                count = 0
        subject = ""
        sender = ""
        if count:
            typ, msg = conn.fetch(str(count).encode(), "(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])")
            if msg and isinstance(msg[0], tuple):
                header = _decode(msg[0][1])
                for line in header.splitlines():
                    low = line.lower()
                    if low.startswith("subject:"):
                        subject = line.split(":", 1)[1].strip()
                    elif low.startswith("from:"):
                        sender = line.split(":", 1)[1].strip()
        return {"ok": True, "route": route, "count": count,
                "last_subject": subject, "last_from": sender}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"登录失败：{type(exc).__name__}: {exc}"}
    finally:
        try:
            conn.logout()
        except Exception:  # noqa: BLE001
            pass


def add(provider: str, email: str, password: str, label: str = "",
        username: str = "", host: str = "") -> dict:
    """校验参数 → 实测 IMAP 登录 → 通过才落盘。"""
    provider = (provider or "aliyun").strip()
    email = (email or "").strip()
    password = password or ""
    username = (username or "").strip() or email
    if provider not in PROVIDERS:
        return {"ok": False, "message": f"不支持的服务商：{provider}"}
    if not _EMAIL_RE.match(email):
        return {"ok": False, "message": "邮箱格式不对（要 name@domain 形式）"}
    if not password.strip():
        return {"ok": False, "message": "客户端授权码/密码不能为空"}
    meta = PROVIDERS[provider]
    host = (host or meta["host"]).strip()
    if not host:
        return {"ok": False, "message": "自定义服务商必须填 IMAP 服务器地址"}
    port = int(meta["port"])

    probe = test_connection(host, username, password, port)
    if not probe.get("ok"):
        return {"ok": False, "message": probe.get("error", "连接测试失败"), "probe": probe}

    with _LOCK:
        rows = _load()
        for r in rows:
            if r.get("email", "").lower() == email.lower() and r.get("username") == username:
                r.update({"provider": provider, "host": host, "password": password,
                          "label": label.strip() or r.get("label") or email,
                          "updated": datetime.now().isoformat(timespec="seconds")})
                _save(rows)
                return {"ok": True, "message": "已更新同邮箱账号", "probe": probe,
                        "id": r["id"]}
        row = {
            "id": secrets.token_hex(6),
            "label": label.strip() or email,
            "email": email,
            "provider": provider,
            "host": host,
            "port": port,
            "username": username,
            "password": password,
            "created": datetime.now().isoformat(timespec="seconds"),
        }
        rows.append(row)
        _save(rows)
    return {"ok": True, "message": "已保存并验证可读信", "probe": probe, "id": row["id"]}


def test_saved(row_id: str) -> dict:
    row = get(row_id)
    if not row:
        return {"ok": False, "error": "邮箱不存在"}
    return test_connection(row.get("host", ""), row.get("username", ""),
                           row.get("password", ""), int(row.get("port", 993)))


def _verification_id_from_link(link: str) -> str:
    m = re.search(r"[?&]verificationId=([A-Za-z0-9_-]{8,64})", link)
    return m.group(1) if m else ""


def _folder_names(conn) -> list[str]:
    """列出 IMAP 文件夹名（取 LIST 响应最后一个引号字段）。"""
    names: list[str] = []
    try:
        typ, data = conn.list()
    except Exception:  # noqa: BLE001
        return names
    for raw in data or []:
        if isinstance(raw, tuple):
            raw = raw[0]
        try:
            line = raw.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            continue
        m = re.search(r'"([^"]*)"\s*$', line)
        name = m.group(1) if m else line.split()[-1]
        if name:
            names.append(name)
    return names


def _junk_folders(conn) -> list[str]:
    """垃圾/广告文件夹。Gmail 的「垃圾邮件」是 UTF-7 编码的 &V4NXPpCuTvY-。"""
    out = []
    for name in _folder_names(conn):
        low = name.lower()
        if ("junk" in low or "spam" in low or "bulk" in low
                or "&v4nxppcutvy-" in low or "垃圾" in name or "广告" in name):
            out.append(name)
    return out


def fetch_sheerid_mails(row_id: str, limit: int = 8) -> dict:
    """登录指定邮箱，取最近的 SheerID 邮件并解析确认链接（含垃圾箱）。"""
    import email
    from email import policy

    row = get(row_id)
    if not row:
        return {"ok": False, "error": "邮箱不存在，请先添加"}
    host = row.get("host") or "imap.gmail.com"
    try:
        conn, route = _imap_connect(host, int(row.get("port", 993)))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"IMAP 连接失败：{type(exc).__name__}: {exc}"}
    mails: list[dict] = []
    try:
        conn.login(row["username"], row["password"])
        folders = ["INBOX"] + _junk_folders(conn)
        picked: list[tuple[str, bytes]] = []
        for folder in folders:
            try:
                typ, _ = conn.select(folder, readonly=True)
                if typ != "OK":
                    continue
                typ, data = conn.search(None, "ALL")
                ids = (data[0].split() if data and data[0] else [])[-40:]
            except Exception:  # noqa: BLE001
                continue
            for mid in reversed(ids):
                typ, raw = conn.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                if not raw or not isinstance(raw[0], tuple):
                    continue
                head = raw[0][1].decode("utf-8", "replace").lower()
                if "sheerid" in head:
                    picked.append((folder, mid))
                if len(picked) >= max(1, limit):
                    break
            if len(picked) >= max(1, limit):
                break
        for folder, mid in picked:
            typ, raw = conn.fetch(mid, "(RFC822)")
            if not typ == "OK" or not raw or not isinstance(raw[0], tuple):
                continue
            msg = email.message_from_bytes(raw[0][1], policy=policy.default)
            body = ""
            try:
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() in ("text/plain", "text/html"):
                            body += part.get_content() or ""
                else:
                    body = msg.get_content() or ""
            except Exception:  # noqa: BLE001
                body = ""
            links = re.findall(r"https?://[^\s\"'<>)]+", body)
            sheer = [l for l in links if "sheerid.com" in l and "verificationId=" in l]
            link = sheer[0] if sheer else ""
            mails.append({
                "date": str(msg.get("Date") or ""),
                "subject": str(msg.get("Subject") or ""),
                "to": str(msg.get("To") or ""),
                "folder": folder,
                "link": link,
                "vid": _verification_id_from_link(link),
            })
        return {"ok": True, "route": route, "email": row.get("email", ""),
                "folders": folders, "mails": mails}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"读信失败：{type(exc).__name__}: {exc}"}
    finally:
        try:
            conn.logout()
        except Exception:  # noqa: BLE001
            pass
