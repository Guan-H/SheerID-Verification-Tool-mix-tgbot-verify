"""SheerID 认证机器人 - Web 管理后台

独立于 Telegram 机器人的管理服务：
    启动:  python -m admin_web.run
    访问:  http://127.0.0.1:8080

配置(.env)：
    ADMIN_WEB_PASSWORD   登录密码（必填，否则无法登录）
    ADMIN_WEB_SECRET     会话密钥（留空则每次启动随机）
    ADMIN_WEB_HOST       监听地址，默认 127.0.0.1（仅本机可访问）
    ADMIN_WEB_PORT       监听端口，默认 8080
"""
import ast
import asyncio
import io
import json
import mimetypes
import os
import random
import re
import secrets
import shutil
import sys
import threading
import time
import zipfile
from datetime import datetime
from functools import wraps
from pathlib import Path
from urllib.parse import quote as urlquote

import httpx
import pymysql
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.datastructures import FileStorage
from pymysql.cursors import DictCursor

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

from admin_web import mailboxes as mailbox_store  # noqa: E402  (需先 load_dotenv)

PHOTO_DIR = BASE_DIR / "data" / "photos"
DOCS_DIR = BASE_DIR / "data" / "docs"
LOG_FILE = BASE_DIR / "logs" / "bot.log"
REQ_LOG = BASE_DIR / "logs" / "sherid_requests.jsonl"
PHOTO_EXTS = {".jpg", ".jpeg", ".png"}
DOC_EXTS = {".jpg", ".jpeg", ".png", ".pdf"}
REF_TEMPLATE_DIR = BASE_DIR / "data" / "reference_templates"
REF_TEMPLATE_PREVIEW_DIR = BASE_DIR / "data" / "reference_templates" / ".previews"
# 用户指定：全部只用这一张 Al-Farabi 在读证明模板，其它模板不再参与生成。
REF_TEMPLATE_IMAGE = "Al-Farabi-Certificate.png"
REQUEST_LOG_MAX = 400

ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "0"))
ADMIN_PASSWORD = os.getenv("ADMIN_WEB_PASSWORD", "")
ADMIN_WEB_HOST = os.getenv("ADMIN_WEB_HOST", "127.0.0.1")
ADMIN_WEB_PORT = int(os.getenv("ADMIN_WEB_PORT", "8080"))
PAGE_SIZE = 30
LOG_LINES = 300

VERIFY_TYPE_NAMES = {
    "gemini_one_pro": "Gemini One Pro",
    "gemini_student": "Gemini One Student",
    "chatgpt_teacher_k12": "ChatGPT Teacher K12",
    "spotify_student": "Spotify Student",
    "bolt_teacher": "Bolt.new Teacher",
    "youtube_student": "YouTube Student",
}

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "tgbot_user"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "tgbot_verify"),
    "charset": "utf8mb4",
    "autocommit": True,
}

app = Flask(__name__)
app.secret_key = os.getenv("ADMIN_WEB_SECRET", "") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=25 * 1024 * 1024,
)

FAILED_LOGINS: dict = {}          # ip -> [fail_count, blocked_until_ts]
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_SECONDS = 120


# --------------------------------------------------------------------------
# 数据库辅助
# --------------------------------------------------------------------------
def db():
    return pymysql.connect(**DB_CONFIG)


def query(sql, args=None, one=False):
    conn = db()
    try:
        with conn.cursor(DictCursor) as cur:
            cur.execute(sql, args or ())
            rows = cur.fetchall()
    finally:
        conn.close()
    return (rows[0] if rows else None) if one else list(rows)


def execute(sql, args=None) -> int:
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args or ())
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def scalar(sql, args=None, default=0):
    row = query(sql, args, one=True)
    if not row:
        return default
    value = next(iter(row.values()))
    return default if value is None else value


# --------------------------------------------------------------------------
# 登录 / CSRF
# --------------------------------------------------------------------------
def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token
app.jinja_env.globals["type_name"] = lambda t: VERIFY_TYPE_NAMES.get(t, t or "-")


def md_lite(text: str):
    """极简 Markdown → HTML：只认 **粗体** 与 ` 代码 `，其余全部转义。

    /status 的文案是给 Telegram 写的 Markdown，直接塞进 <pre> 会露出 **；
    做一个只认这两种标记的渲染器，既不引入 markdown 依赖，也不给自己开 XSS 口子
    （先 escape 再替换，输出用 Markup 标记为安全）。
    """
    from markupsafe import Markup, escape

    out = str(escape(text if text is not None else ""))
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out, flags=re.S)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return Markup(out)


app.jinja_env.filters["md_lite"] = md_lite



def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapper


@app.before_request
def csrf_protect():
    if request.method == "POST" and request.endpoint not in ("login",):
        token = session.get("csrf")
        if not token or request.form.get("csrf") != token:
            abort(400, "CSRF 校验失败，请刷新页面后重试")


def _login_blocked(ip: str) -> bool:
    rec = FAILED_LOGINS.get(ip)
    if not rec:
        return False
    if rec[1] and time.time() < rec[1]:
        return True
    if rec[1] and time.time() >= rec[1]:
        FAILED_LOGINS.pop(ip, None)
    return False


def _record_login_fail(ip: str) -> None:
    rec = FAILED_LOGINS.setdefault(ip, [0, 0])
    rec[0] += 1
    if rec[0] >= LOGIN_MAX_FAILS:
        rec[1] = time.time() + LOGIN_LOCK_SECONDS


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        ip = request.remote_addr or "unknown"
        if _login_blocked(ip):
            error = f"尝试次数过多，请 {LOGIN_LOCK_SECONDS // 60} 分钟后再试"
        elif not ADMIN_PASSWORD:
            error = "尚未设置 ADMIN_WEB_PASSWORD，请先在 .env 中配置并重启服务"
        elif secrets.compare_digest(request.form.get("password", ""), ADMIN_PASSWORD):
            session.clear()
            session["admin"] = ADMIN_USER_ID
            session["csrf"] = secrets.token_hex(16)
            FAILED_LOGINS.pop(ip, None)
            target = request.args.get("next") or url_for("dashboard")
            if not target.startswith("/"):
                target = url_for("dashboard")
            return redirect(target)
        else:
            _record_login_fail(ip)
            error = "密码错误"

    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# --------------------------------------------------------------------------
# 概览
# --------------------------------------------------------------------------
@app.route("/")
@login_required
def dashboard():
    stats = {
        "users": scalar("SELECT COUNT(*) FROM users"),
        "users_today": scalar(
            "SELECT COUNT(*) FROM users WHERE DATE(created_at) = CURDATE()"
        ),
        "verifications": scalar("SELECT COUNT(*) FROM verifications"),
        "verifications_today": scalar(
            "SELECT COUNT(*) FROM verifications WHERE DATE(created_at) = CURDATE()"
        ),
        "success": scalar("SELECT COUNT(*) FROM verifications WHERE status='success'"),
        "failed": scalar("SELECT COUNT(*) FROM verifications WHERE status='failed'"),
        "credits": scalar("SELECT COALESCE(SUM(balance),0) FROM users"),
        "key_count": scalar("SELECT COUNT(*) FROM card_keys"),
        "photos": len(list_photos()),
        "doc_dirs": len(list_docs_dirs()),
    }

    recent = query(
        "SELECT * FROM verifications ORDER BY id DESC LIMIT 8"
    )

    last_log = None
    if LOG_FILE.is_file():
        last_log = datetime.fromtimestamp(LOG_FILE.stat().st_mtime)

    return render_template(
        "dashboard.html",
        title="概览",
        active="dashboard",
        stats=stats,
        recent=recent,
        last_log=last_log,
    )


# --------------------------------------------------------------------------
# 用户管理
# --------------------------------------------------------------------------
@app.route("/users")
@login_required
def users():
    q = (request.args.get("q") or "").strip()
    page = max(1, int(request.args.get("page", 1) or 1))

    where, args = "", []
    if q:
        where = (
            "WHERE user_id = %s OR username LIKE %s OR full_name LIKE %s"
        )
        args = [q if q.isdigit() else -1, f"%{q}%", f"%{q}%"]
        if not q.isdigit():
            where = "WHERE username LIKE %s OR full_name LIKE %s"
            args = [f"%{q}%", f"%{q}%"]

    total = scalar(f"SELECT COUNT(*) FROM users {where}", args)
    rows = query(
        f"SELECT * FROM users {where} ORDER BY created_at DESC LIMIT %s OFFSET %s",
        args + [PAGE_SIZE, (page - 1) * PAGE_SIZE],
    )

    # 每个用户最近一次认证时间 / 次数
    for row in rows:
        row["verify_count"] = scalar(
            "SELECT COUNT(*) FROM verifications WHERE user_id = %s", [row["user_id"]]
        )
        last = query(
            "SELECT created_at FROM verifications WHERE user_id = %s "
            "ORDER BY id DESC LIMIT 1",
            [row["user_id"]],
            one=True,
        )
        row["last_verify"] = last["created_at"] if last else None

    return render_template(
        "users.html",
        title="用户管理",
        active="users",
        users=rows,
        q=q,
        page=page,
        pages=max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE),
        total=total,
    )


@app.route("/users/<int:uid>/balance", methods=["POST"])
@login_required
def user_balance(uid: int):
    try:
        amount = int(request.form.get("amount", "0"))
    except ValueError:
        flash("积分数量必须是整数", "error")
        return redirect(url_for("users", q=request.form.get("q", "")))

    if amount == 0:
        flash("积分数量不能为 0", "error")
    elif execute(
        "UPDATE users SET balance = balance + %s WHERE user_id = %s", [amount, uid]
    ):
        flash(f"用户 {uid} 积分已调整 {amount:+d}", "ok")
    else:
        flash(f"用户 {uid} 不存在", "error")
    return redirect(url_for("users", q=request.form.get("q", "")))


@app.route("/users/<int:uid>/block", methods=["POST"])
@login_required
def user_block(uid: int):
    action = request.form.get("action", "block")
    if uid == ADMIN_USER_ID and action == "block":
        flash("不能拉黑管理员账号", "error")
    elif execute(
        "UPDATE users SET is_blocked = %s WHERE user_id = %s",
        [1 if action == "block" else 0, uid],
    ):
        flash(f"用户 {uid} 已{'拉黑' if action == 'block' else '取消拉黑'}", "ok")
    else:
        flash(f"用户 {uid} 不存在", "error")
    return redirect(url_for("users", q=request.form.get("q", "")))


# --------------------------------------------------------------------------
# 验证记录
# --------------------------------------------------------------------------
def _lookup_state(raw: str) -> dict:
    """实时查一单 SheerID 的状态（只读，不落库、不扣积分）。

    完全复用机器人 /status 的实现（handlers/status_commands.py），保证两边
    看到的 currentStep / errorIds / 文档审核结果一字不差。
    """
    from handlers.status_commands import (
        DOC_LABELS,
        ERROR_LABELS,
        STEP_LABELS,
        fetch_state,
        parse_vid,
        render_state,
    )

    raw = (raw or "").strip()
    if not raw:
        return {}
    vid = parse_vid(raw)
    if not vid:
        return {"raw": raw,
                "error": "没认出 verificationId。可贴完整链接 "
                         "https://services.sheerid.com/verify/<PROGRAM_ID>/?verificationId=<VID>"}
    # 先按 .env 里的 SHEERID_PROXY 走；代理挂了（本机常见：socks5 客户端没开）
    # 就自动回退到直连，并把「实际走了哪条路」显示出来——否则页面上只会看到
    # 「查询失败」，看不出是单子的问题还是代理的问题。
    proxy = os.getenv("SHEERID_PROXY", "").strip()
    route = "proxy" if proxy else "direct"
    state = fetch_state(vid)
    if state is None and proxy:
        saved = os.environ.pop("SHEERID_PROXY", None)
        try:
            state = fetch_state(vid)
        finally:
            if saved:
                os.environ["SHEERID_PROXY"] = saved
        if state is not None:
            route = "fallback"
    if state is None:
        return {"vid": vid,
                "error": (f"查询失败：{('代理 ' + proxy + ' 与直连都不通') if proxy else '直连不通'}，"
                          "或这单已被清理。")}
    if state.get("_rate_limited"):
        return {"vid": vid, "error": "被 SheerID 限流（HTTP 429），等 1-2 分钟再查。"}

    step = state.get("currentStep") or ""
    docs = []
    for doc in ((state.get("lastResponse") or {}).get("documents") or []):
        if not isinstance(doc, dict):
            continue
        dt = doc.get("documentType") or doc.get("type") or "?"
        docs.append({"type": doc.get("documentType") or doc.get("type") or "?",
                     "label": DOC_LABELS.get(dt, dt),
                     "status": doc.get("status") or doc.get("reviewStatus") or "?"})
    errors = [(e, ERROR_LABELS.get(e, "")) for e in (state.get("errorIds") or [])]
    order = list(STEP_LABELS.keys())
    cur = order.index(step) if step in order else -1
    steps = []
    for i, key in enumerate(order):
        if key in ("success", "reward", "complete", "error"):
            continue          # 这些是终态，单独用 badge 表示，不占进度条
        mark = "done" if 0 <= cur > i else ("active" if i == cur else "todo")
        steps.append({"key": key, "label": STEP_LABELS[key], "mark": mark})
    local = query("SELECT id FROM verifications WHERE verification_id = %s", [vid], one=True)
    return {
        "vid": vid,
        "step": step,
        "step_label": STEP_LABELS.get(step, step or "?"),
        "ok": step in ("success", "reward", "complete"),
        "level": ("ok" if step in ("success", "reward", "complete")
                  else "bad" if step == "error" else "warn"),
        "errors": errors,
        "docs": docs,
        "steps": steps,
        "terminal": step in ("success", "reward", "complete", "error"),
        "state": state,
        "local_id": (local or {}).get("id"),
        "text": render_state(vid, state),
        "json": json.dumps(state, ensure_ascii=False, indent=2),
        "queried_at": time.strftime("%H:%M:%S"),
        "route": route,
        "proxy": proxy,
    }


@app.route("/verifications")
@login_required
def verifications():
    vtype = (request.args.get("type") or "").strip()
    status = (request.args.get("status") or "").strip()
    q = (request.args.get("q") or "").strip()
    vid_arg = (request.args.get("vid") or "").strip()
    page = max(1, int(request.args.get("page", 1) or 1))
    lookup = _lookup_state(vid_arg) if vid_arg else {}

    conds, args = [], []
    if vtype:
        conds.append("verification_type = %s")
        args.append(vtype)
    if status:
        conds.append("status = %s")
        args.append(status)
    if q:
        conds.append(
            "(verification_id LIKE %s OR verification_url LIKE %s OR user_id = %s)"
        )
        args += [f"%{q}%", f"%{q}%", q if q.isdigit() else -1]
    where = ("WHERE " + " AND ".join(conds)) if conds else ""

    total = scalar(f"SELECT COUNT(*) FROM verifications {where}", args)
    rows = query(
        f"SELECT * FROM verifications {where} ORDER BY id DESC LIMIT %s OFFSET %s",
        args + [PAGE_SIZE, (page - 1) * PAGE_SIZE],
    )

    return render_template(
        "verifications.html",
        title="验证记录",
        active="verifications",
        rows=rows,
        vtype=vtype,
        status=status,
        q=q,
        page=page,
        pages=max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE),
        total=total,
        type_names=VERIFY_TYPE_NAMES,
        vid=vid_arg,
        lookup=lookup,
    )


# --------------------------------------------------------------------------
# 验证接口工具（手填 verificationId：查状态 / 取消上传 / 过期验证）
# --------------------------------------------------------------------------
# 手动提交身份用：国家代码 -> 显示名 / locale / 是否要求美国州后缀
SHEERID_SUBMIT_COUNTRIES = {
    "US": {"label": "美国", "locale": "en-US", "require_us": True},
    "JP": {"label": "日本", "locale": "ja-JP", "require_us": False},
    "KZ": {"label": "哈萨克斯坦", "locale": "en-US", "require_us": False},
}


def sheerid_school_options() -> dict:
    """按国家给出可选院校名（US/JP 从配置池，KZ 用指定的 Al-Farabi）。"""
    try:
        from onestudent import config as _cfg

        us = sorted({u["name"] for u in _cfg.get_universities("US") if u.get("name")})
        jp = sorted({u["name"] for u in _cfg.get_universities("JP") if u.get("name")})
    except Exception:  # noqa: BLE001
        us, jp = [], []
    return {
        "US": us,
        "JP": jp,
        "KZ": ["Al-Farabi Kazakh National University"],
    }


def _sheerid_submit_identity(vid: str, first: str, last: str, dob: str,
                             email: str, country: str, school: str,
                             progress_cb=None, cancel_event=None,
                             headless: "bool | None" = None) -> dict:
    """手动填的身份信息提交到 collectStudentPersonalInfo。

    该步骤有 Cloudflare Turnstile 人机校验：纯 httpx POST 实测会被
    invalidCaptchaToken 拒绝。这里复用 verify6 的 Camoufox 浏览器流程——
    真填表、让页面自己过 Turnstile、再带 captchaToken 提交。

    progress_cb(stage) / cancel_event 用于后台任务的进度显示与手动停止。
    """
    from contextlib import contextmanager
    from utils.sheerid_org import resolve

    meta = SHEERID_SUBMIT_COUNTRIES.get(country, SHEERID_SUBMIT_COUNTRIES["US"])
    org_id, org_name, aliases = 0, school, []
    hits = []
    try:
        cands = resolve(school)
        hits = [
            {"id": c["id"], "name": c["name"], "score": c["score"]}
            for c in cands
            if (not meta["require_us"] or c["us"]) and c["score"] >= 0
        ][:8]
        if hits:
            org_id, org_name = hits[0]["id"], hits[0]["name"]
            aliases = [c["name"] for c in hits[1:]]
    except Exception as exc:  # noqa: BLE001
        hits = [{"error": f"{type(exc).__name__}: {exc}"}]

    country_text = {"US": "美国", "JP": "日本", "KZ": "Kazakhstan"}.get(country, "美国")
    browser_locale = {"US": "en-US", "JP": "ja-JP", "KZ": "en-US"}.get(country, "en-US")

    @contextmanager
    def _env(**overrides):
        saved = {k: os.environ.get(k) for k in overrides}
        for k, v in overrides.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = str(v)
        try:
            yield
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    try:
        from onestudent import config as _cfg
        from onestudent.browser_flow import submit_student_info

        with _env(SHEERID_COUNTRY=country_text,
                  SHEERID_BROWSER_LOCALE=browser_locale,
                  SHEERID_REGION=country):
            outcome = asyncio.run(submit_student_info(
                verification_id=vid,
                program_id=_cfg.PROGRAM_ID,
                first_name=first, last_name=last, birth_date=dob, email=email,
                organization_name=org_name,
                organization_aliases=aliases,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
                headless=headless,
            ))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False,
                "error": f"浏览器身份提交异常：{type(exc).__name__}: {exc}",
                "organization": {"id": org_id, "name": org_name, "candidates": hits}}

    payload = outcome.get("data") or {}
    try:
        text = json.dumps(payload, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        text = str(payload)[:2000]
    diag = outcome.get("diagnostics") or {}
    return {
        "ok": bool(outcome.get("ok")),
        "status_code": outcome.get("status"),
        "route": "浏览器",
        "organization": {"id": org_id, "name": org_name, "candidates": hits},
        "json": payload if isinstance(payload, dict) else None,
        "text": (outcome.get("error") or text)[:3000],
        "diagnostics": {k: diag.get(k) for k in
                        ("engine", "form", "country_picked", "school_picked",
                         "turnstile_token_len", "clicks", "page_text") if k in diag},
    }


SHEERID_CANCEL_STEPS = {
    "docUpload": "取消文档上传",
    "sso": "取消 SSO 登录",
    "emailLoop": "取消邮箱验证循环",
}


def _sheerid_action(vid: str, action: str, step: str = "docUpload") -> dict:
    """直接调用 SheerID 的写接口；优先走 .env 代理，失败自动退回直连。"""
    from handlers.status_commands import SHEERID_BASE, _client

    if action == "cancel":
        if step not in SHEERID_CANCEL_STEPS:
            return {"ok": False, "error": f"不支持的取消步骤：{step}"}
        method, path = "DELETE", f"/rest/v2/verification/{vid}/step/{step}"
    elif action == "expire":
        method, path = "POST", f"/rest/v2/verification/{vid}/expire"
    else:
        return {"ok": False, "error": f"不支持的操作：{action}"}
    url = f"{SHEERID_BASE}{path}"

    proxy = os.getenv("SHEERID_PROXY", "").strip()
    attempts = [True, False] if proxy else [False]
    last_err = ""
    for use_proxy in attempts:
        saved = None
        if not use_proxy and proxy:
            saved = os.environ.pop("SHEERID_PROXY", None)
        try:
            with _client() as c:
                r = c.request(method, url)
            text = r.text or ""
            try:
                payload = json.loads(text)
            except Exception:  # noqa: BLE001
                payload = None
            return {
                "ok": 200 <= r.status_code < 300,
                "status_code": r.status_code,
                "method": method,
                "url": url,
                "route": "proxy" if use_proxy else "direct",
                "json": payload,
                "text": text[:4000],
            }
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {exc}"
        finally:
            if saved:
                os.environ["SHEERID_PROXY"] = saved
    return {"ok": False, "error": f"请求失败（{'代理→直连' if proxy else '直连'}）：{last_err}",
            "method": method, "url": url}


@app.route("/verification-tools", methods=["GET", "POST"])
@login_required
def verification_tools():
    current_vid = request.args.get("vid", "") if request.method == "GET" else (request.form.get("vid") or "")
    result = None
    submit_form = {}
    submit_job = None
    job_id = (request.args.get("job") or "").strip() if request.method == "GET" else ""
    if job_id:
        submit_job = _job_snapshot(job_id)
        if submit_job and submit_job.get("kind") == "submit":
            submit_form = dict(submit_job["meta"].get("submit_form") or {})
            # 身份四项不回填：上一次任务的姓名/生日/邮箱留在表单里，用户改了别的字段
            # 再点提交，就会把旧身份又发一遍（曾出现“填了 ZhiShu 却提交 Ya Rou”）。
            for stale in ("first_name", "last_name", "birth_date", "email"):
                submit_form.pop(stale, None)
            current_vid = current_vid or submit_job["meta"].get("vid", "")
    if request.method == "POST":
        from handlers.status_commands import parse_vid

        action = (request.form.get("action") or "status").strip()
        step = (request.form.get("step") or "docUpload").strip()
        vid = parse_vid(current_vid)
        if not vid:
            result = {"ok": False, "action": action,
                      "error": "没认出 verificationId。可贴完整 SheerID 链接或 24 位 id。"}
        elif action == "status":
            lookup = _lookup_state(vid)
            result = {"ok": not bool(lookup.get("error")), "action": action, "vid": vid, "lookup": lookup}
        else:
            result = _sheerid_action(vid, action, step)
            result.update({"action": action, "vid": vid, "step": step})
    return render_template(
        "verification_tools.html",
        title="验证接口工具",
        active="verification-tools",
        vid=current_vid,
        result=result,
        cancel_steps=SHEERID_CANCEL_STEPS,
        countries=SHEERID_SUBMIT_COUNTRIES,
        school_options=sheerid_school_options(),
        submit_form=submit_form,
        submit_job=submit_job,
        mailboxes=mailbox_store.public_list(),
        mailbox_providers=mailbox_store.PROVIDERS,
        mb_result=request.args.get("mb", ""),
        mb_msg=request.args.get("msg", ""),
    )


@app.route("/mailboxes/add", methods=["POST"])
@login_required
def mailbox_add():
    provider = (request.form.get("provider") or "aliyun").strip()
    email = (request.form.get("email") or "").strip()
    password = request.form.get("password") or ""
    label = (request.form.get("label") or "").strip()
    username = (request.form.get("username") or "").strip()
    host = (request.form.get("host") or "").strip()
    res = mailbox_store.add(provider=provider, email=email, password=password,
                            label=label, username=username, host=host)
    return redirect(url_for("verification_tools", vid=(request.form.get("vid") or ""),
                            mb="ok" if res.get("ok") else "err",
                            msg=res.get("message", "")))


@app.route("/mailboxes/test", methods=["POST"])
@login_required
def mailbox_test():
    row_id = (request.form.get("id") or "").strip()
    res = mailbox_store.test_saved(row_id)
    probe = res.get("probe") if isinstance(res, dict) else None
    if res.get("ok"):
        msg = f"可读信：最新 {res.get('count', 0)} 封，主题「{(res.get('last_subject') or '')[:40]}」"
    else:
        msg = res.get("error", "测试失败")
    return redirect(url_for("verification_tools", vid=(request.form.get("vid") or ""),
                            mb="ok" if res.get("ok") else "err", msg=msg))


@app.route("/mailboxes/delete", methods=["POST"])
@login_required
def mailbox_delete():
    row_id = (request.form.get("id") or "").strip()
    ok = mailbox_store.remove(row_id)
    return redirect(url_for("verification_tools", vid=(request.form.get("vid") or ""),
                            mb="ok" if ok else "err",
                            msg="已删除该邮箱" if ok else "邮箱不存在"))


@app.route("/verification-tools/read-mail", methods=["POST"])
@login_required
def verification_read_mail():
    """读指定邮箱里该单的确认信，返回 JSON（页面按钮用）。"""
    from handlers.status_commands import parse_vid

    row_id = (request.form.get("mailbox_id") or "").strip()
    vid = parse_vid(request.form.get("vid") or "") or ""
    if not row_id:
        return jsonify({"ok": False, "error": "先在下拉框里选一个收信邮箱"})
    if not vid:
        return jsonify({"ok": False, "error": "先填一个能认出来的 verificationId / 链接"})
    got = mailbox_store.fetch_sheerid_mails(row_id, limit=8)
    if not got.get("ok"):
        return jsonify({"ok": False, "error": got.get("error", "读取失败")})
    mails = got.get("mails", [])
    hit = next((m for m in mails if (m.get("vid") or "").lower() == vid.lower()), None)
    return jsonify({
        "ok": True,
        "mailbox": got.get("email", ""),
        "match": hit,
        "mails": [{k: m.get(k) for k in ("date", "subject", "to", "vid", "link")}
                  for m in mails],
    })


def _sheerid_upload_documents(vid: str, files: "list[tuple[bytes, str, str]]",
                              progress_cb=None, cancel_event=None) -> dict:
    """verify6 的提交段：POST docUpload → PUT S3 → POST completeDocUpload。

    用于已在 docUpload 步骤的验证单；调用方提供要提交的文件字节，不生成身份。
    优先走 .env 的 SHEERID_PROXY，失败自动退回直连（与 _sheerid_action 一致）。
    progress_cb(stage) / cancel_event 用于后台任务的进度显示与手动停止。
    """
    from onestudent.anti_detect import get_headers

    def _progress(stage):
        if cancel_event is not None and cancel_event.is_set():
            raise SubmitStopped("用户手动停止")
        if progress_cb:
            try:
                progress_cb(stage)
            except Exception:  # noqa: BLE001
                pass

    api = "https://services.sheerid.com/rest/v2"
    attempts = [True, False] if os.getenv("SHEERID_PROXY", "").strip() else [False]
    last_err = ""
    for use_proxy in attempts:
        saved = None
        try:
            if not use_proxy and os.getenv("SHEERID_PROXY", "").strip():
                saved = os.environ.pop("SHEERID_PROXY", None)
            proxy = os.getenv("SHEERID_PROXY", "").strip() or None
            with httpx.Client(timeout=60.0, proxy=proxy) as client:
                headers = get_headers()

                def req(method, url, **kw):
                    return client.request(method, url, headers=headers, **kw)

                # Step 1: 当前状态确认（只读）
                _progress("查询验证单当前状态")
                r = req("GET", f"{api}/verification/{vid}")
                state = r.json() if r.text else {}
                step = state.get("currentStep") if isinstance(state, dict) else ""
                if step == "emailLoop":
                    # 身份提交后 SheerID 会先停在这一步等邮箱确认，docUpload 还没开放。
                    return {"ok": False, "status_code": r.status_code, "state": state,
                            "need_email_confirm": True,
                            "error": "当前单子停在 emailLoop（等邮箱确认）："
                                     "请先点确认邮件里的链接，状态推进到 docUpload 后再上传。"}
                if step not in ("docUpload", "pending", "sso",
                                "collectStudentPersonalInfo"):
                    return {"ok": False,
                            "error": f"当前步骤 {step or '未知'} 不允许上传材料：{_state_error_summary(state)}",
                            "status_code": r.status_code, "state": state}

                # Step 2: 取消 SSO（如有，DELETE 推进到 docUpload）
                if step == "sso":
                    req("DELETE", f"{api}/verification/{vid}/step/sso")

                # Step 3: 申请上传链接
                _progress("申请文档上传链接")
                r = req("POST", f"{api}/verification/{vid}/step/docUpload",
                        json={"files": [
                            {"fileName": name, "mimeType": mime, "fileSize": len(data)}
                            for data, name, mime in files
                        ]})
                data_resp = r.json() if r.text else {}
                urls = data_resp.get("documents") or []
                if r.status_code >= 400 or not urls:
                    body = (r.text or "")[:400].replace("\n", " ")
                    return {"ok": False, "status_code": r.status_code,
                            "error": f"申请上传链接失败（HTTP {r.status_code}）：{body}",
                            "response": str(data_resp)[:2000]}
                _progress("上传文件到 S3")
                uploaded = []
                for i, (blob, name, mime) in enumerate(files):
                    if i >= len(urls):
                        break
                    url = urls[i].get("uploadUrl")
                    if not url:
                        continue
                    up = client.put(url, content=blob,
                                    headers={"Content-Type": mime}, timeout=60.0)
                    uploaded.append({"name": name, "http": up.status_code,
                                     "ok": 200 <= up.status_code < 300})
                bad = [u for u in uploaded if not u["ok"]]
                if bad:
                    return {"ok": False, "status_code": r.status_code,
                            "error": "S3 上传失败：" + ", ".join(
                                f'{u["name"]}(HTTP {u["http"]})' for u in bad),
                            "uploaded": uploaded}
                if not uploaded:
                    return {"ok": False, "status_code": r.status_code,
                            "error": "没有可用的上传 URL，文件未上传"}

                # Step 4: 完成上传，推进到审核
                _progress("完成上传")
                r = req("POST", f"{api}/verification/{vid}/step/completeDocUpload")
                final_resp = r.json() if r.text else {}
                final_step = final_resp.get("currentStep") if isinstance(final_resp, dict) else ""
                ok = 200 <= r.status_code < 300 and final_step != "error"
                out = {
                    "ok": ok,
                    "status_code": r.status_code,
                    "route": "proxy" if use_proxy else "direct",
                    "final_step": final_step,
                    "uploaded": uploaded,
                    "redirect_url": (final_resp.get("redirectUrl") or "") if isinstance(final_resp, dict) else "",
                    "response": str(final_resp)[:2000],
                }
                if not ok:
                    out["error"] = (f"完成上传失败（HTTP {r.status_code}，"
                                    f"state={final_step or '未知'}）："
                                    f"{(r.text or '')[:300]}")
                return out
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {exc}"
        finally:
            if saved:
                os.environ["SHEERID_PROXY"] = saved
    return {"ok": False, "error": f"请求失败（{'代理→直连' if os.getenv('SHEERID_PROXY', '').strip() else '直连'}）：{last_err}"}


# ── 手动提交进度阶段 → 百分比（submit 没有"文件数"概念，按阶段映射） ─────────
SUBMIT_STAGES = {
    "准备中": 5,
    "查询验证单当前状态": 12,
    "解析大学组织": 18,
    "打开验证页": 25,
    "等待表单加载": 32,
    "选择国家和大学": 40,
    "填写出生日期和姓名邮箱": 48,
    "等待人机校验（Turnstile，可能需 30-90 秒）": 60,
    "提交身份信息": 70,
    "等待确认邮件": 74,
    "打开确认链接": 76,
    "等待状态推进": 77,
    "保存文件副本": 78,
    "申请文档上传链接": 85,
    "上传文件到 S3": 92,
    "完成上传": 97,
}


def _submit_pct(job: dict) -> int:
    if job["state"] == "done":
        return 100
    if job["state"] in ("error", "stopped"):
        return int(job.get("pct") or 0)
    cur = job.get("current") or ""
    pct = job.get("pct")
    if pct is None:
        pct = SUBMIT_STAGES.get(cur)
    if pct is None:
        for stage, val in SUBMIT_STAGES.items():
            if stage in cur:
                pct = val
                break
    return int(pct or 5)


def _sheerid_state(vid: str):
    """GET 单子当前状态（代理失败自动回退直连）。返回 (step 小写, state dict)。"""
    from handlers.status_commands import fetch_state

    proxy = os.getenv("SHEERID_PROXY", "").strip()
    st = fetch_state(vid)
    if st is None and proxy:
        saved = os.environ.pop("SHEERID_PROXY", None)
        try:
            st = fetch_state(vid)
        finally:
            if saved:
                os.environ["SHEERID_PROXY"] = saved
    st = st or {}
    return (st.get("currentStep") or "").lower(), st


def _state_error_summary(state: dict) -> str:
    """把 SheerID 的 errorIds / errorDetailId 翻成一句能看懂的原因。

    官方 swagger 的 ErrorDetailId 枚举里有 personLimit / troubleVerifying /
    unableToVerify / vpnsNotAllowed 等；这里只做语义补充，不改变判定。
    """
    state = state if isinstance(state, dict) else {}
    errs = [str(x) for x in (state.get("errorIds") or []) if x]
    detail = str(state.get("errorDetailId") or "")
    sysmsg = str(state.get("systemErrorMessage") or "")
    hints = {
        "personlimit": "该身份已超过 SheerID 允许的验证次数（personLimit），换人或换新单",
        "troubleverifying": "SheerID 无法核验该身份（troubleVerifying），通常与邮箱域/身份不匹配有关",
        "unabletoverify": "SheerID 判定无法核验（unableToVerify）",
        "vpnnotallowed": "检测到代理/VPN（vpnNotAllowed），换干净网络",
        "vpnsnotallowed": "检测到代理/VPN（vpnsNotAllowed），换干净网络",
        "govidmismatch": "证件信息与填写的身份不一致（govIdMismatch）",
    }
    parts = []
    if errs:
        parts.append(",".join(errs))
    if detail:
        parts.append(detail)
    head = "/".join(parts) or "未给出错误码"
    hint = hints.get(detail.lower(), "")
    return head + (f"：{hint}" if hint else "") + (f"（{sysmsg}）" if sysmsg else "")


def _wait_confirm_mail(job_id: str, vid: str, mailbox_id: str, cancel, timeout=None):
    """轮询邮箱（收件箱 + 垃圾箱）等这一单的确认信。

    返回命中的邮件 dict（含 link/folder/date/subject），超时返回 None。
    期间每 8 秒查一次，每 30 秒往任务日志写一行，前端能看到还在等。
    """
    wait_s = timeout or int(os.getenv("SHEERID_EMAIL_WAIT", "180") or 180)
    deadline = time.time() + max(30, wait_s)
    started = time.time()
    last_note = 0.0
    while time.time() < deadline:
        _submit_check_stop(job_id)
        if cancel.is_set():
            raise SubmitStopped("用户手动停止")
        got = mailbox_store.fetch_sheerid_mails(mailbox_id, limit=6)
        if got.get("ok"):
            hit = next((m for m in got.get("mails", [])
                        if (m.get("vid") or "").lower() == vid.lower()), None)
            if hit and hit.get("link"):
                _job_log(job_id, f"找到确认信（{hit.get('folder') or 'INBOX'}）：{hit.get('subject','')[:40]}")
                return hit
            if time.time() - last_note > 30:
                last_note = time.time()
                _job_log(job_id, f"邮箱里还没有这单的确认信（收件箱+垃圾箱，已等 {int(time.time()-started)}s）")
        elif time.time() - last_note > 30:
            last_note = time.time()
            _job_log(job_id, f"读信失败：{str(got.get('error',''))[:120]}")
        if cancel.wait(8):
            raise SubmitStopped("用户手动停止")
    return None


def _run_submit(job_id: str, vid: str, first: str, last: str, dob: str,
                email: str, country: str, school: str,
                files: "list[tuple[bytes, str, str]]", want_identity: bool,
                show_browser: bool = True, mailbox_id: str = "") -> None:
    """后台线程：跑身份提交 + 文件上传，逐步写回 job 供页面轮询。"""
    from onestudent.browser_flow import BrowserStopped

    cancel = _submit_cancel_event(job_id)
    result = {"action": "submit", "vid": vid}

    def progress(stage: str):
        _submit_check_stop(job_id)
        _job_update(job_id, current=stage,
                    pct=_submit_pct({"current": stage, "state": "running"}))
        _job_log(job_id, stage)

    def done(state: str, current: str = "", **extra):
        result.update(extra)
        result["ok"] = state == "done"
        if state == "done":
            pct = 100
        else:
            with GEN_JOBS_LOCK:
                last_job = GEN_JOBS.get(job_id) or {}
            # 保留最后一个真实阶段的百分比（停止/出错时 current 被改成"正在停止…"）。
            pct = int(last_job.get("pct") or _submit_pct(last_job))
        final_current = "完成" if state == "done" else (current or "出错")
        with GEN_JOBS_LOCK:
            job = GEN_JOBS.get(job_id)
            if job is not None:
                job.update(state=state, ended=time.time(), current=final_current,
                           pct=pct, result=result)
        _job_log(job_id, "完成" if state == "done" else final_current)

    try:
        progress("准备中")
        failed = False
        step_now = ""
        if want_identity:
            progress("解析大学组织")
            _job_log(job_id, f"身份：{first} {last} · {dob} · {email} · {country} · {school}")
            app.logger.info(
                "submit identity job=%s vid=%s first=%r last=%r dob=%r email=%r country=%s school=%s",
                job_id, vid, first, last, dob, email, country, school)
            ident = _sheerid_submit_identity(
                vid, first, last, dob, email, country, school,
                progress_cb=progress, cancel_event=cancel,
                headless=not show_browser)
            result["identity"] = ident
            _job_update(job_id, identity=ident)
            if not ident.get("ok"):
                failed = True
                detail = ident.get("error") or (ident.get("text") or "")[:300]
                result["error"] = "身份信息提交失败，未上传文件：" + str(detail)
            else:
                step_now, _state = _sheerid_state(vid)
                result["step_after_identity"] = step_now
                # 身份提交后 SheerID 通常先停在 emailLoop：自动等确认信 → 打开链接 → 等状态推进
                if step_now == "emailloop":
                    if mailbox_id:
                        progress("等待确认邮件")
                        hit = _wait_confirm_mail(job_id, vid, mailbox_id, cancel)
                        if hit:
                            result["confirm_link"] = hit.get("link") or ""
                            result["confirm_mail"] = {"date": hit.get("date"),
                                                      "subject": hit.get("subject"),
                                                      "folder": hit.get("folder")}
                            progress("打开确认链接")
                            from onestudent.browser_flow import open_confirm_link
                            opened = asyncio.run(open_confirm_link(
                                hit["link"], headless=not show_browser))
                            result["confirm_open"] = {k: opened.get(k)
                                                      for k in ("ok", "error", "final_url")}
                            progress("等待状态推进")
                            step2 = step_now
                            for _ in range(20):
                                _submit_check_stop(job_id)
                                if cancel.wait(3):
                                    raise SubmitStopped("用户手动停止")
                                step2, _st2 = _sheerid_state(vid)
                                if step2 and step2 != "emailloop":
                                    break
                            step_now = step2
                            result["step_after_confirm"] = step2
                        else:
                            result["need_email_confirm"] = True
                            result["error"] = ("已提交身份，但等待确认信超时（收件箱+垃圾箱都查过）："
                                               "材料未上传。可确认邮箱是否收到信，或换收信邮箱后重试。")
                    else:
                        result["need_email_confirm"] = True
                        result["error"] = ("已提交身份，单子停在 emailLoop（等邮箱确认）："
                                           "本次没选「收信邮箱」，无法自动取确认链接；"
                                           "请先在邮箱下拉框选一个已保存邮箱再提交。")
                # 身份提交后 SheerID 直接判死（风控 / 次数限制）→ 上传没有意义，立刻报原因
                if step_now == "error":
                    result["error"] = ("身份已提交，但 SheerID 直接判定失败："
                                       + _state_error_summary(_state))
                    result["state"] = {k: _state.get(k) for k in (
                        "currentStep", "errorIds", "errorDetailId",
                        "systemErrorMessage", "updated")}
                    _job_log(job_id, "SheerID 判定：" + _state_error_summary(_state))
                    failed = True
                # 仍停在 emailLoop → 不尝试上传（docUpload 未开放，必 400）
                if step_now == "emailloop":
                    failed = True
        if not failed:
            if files:
                progress("保存文件副本")
                saved_dir = None
                try:
                    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                    saved_dir = BASE_DIR / "data" / "manual_submits" / vid / stamp
                    saved_dir.mkdir(parents=True, exist_ok=True)
                    for blob, name, _mime in files:
                        (saved_dir / name).write_bytes(blob)
                except Exception:  # noqa: BLE001
                    saved_dir = None
                up = _sheerid_upload_documents(
                    vid, files, progress_cb=progress, cancel_event=cancel)
                result.update(up)
                result.update({
                    "files": [{"name": n, "mime": m, "size": len(b)} for b, n, m in files],
                    "saved_dir": str(saved_dir) if saved_dir else None,
                })
                if not up.get("ok"):
                    # 关键：上传失败不能显示“完成”。身份成功但材料没上去，必须明确报错。
                    result["error"] = "身份已提交，但材料上传失败：" + str(
                        up.get("error") or f"HTTP {up.get('status_code') or '-'}")
                    done("error", current="上传失败")
                    return
            else:
                result["message"] = "身份已提交；本次未选择文件，材料上传已跳过。"
        if failed:
            # 身份失败 / 被风控判死 / 等确认信超时：明确报错，不能显示“完成”
            label = "身份提交失败"
            if result.get("need_email_confirm"):
                label = "等待邮箱确认"
            elif step_now == "error":
                label = "身份被 SheerID 拒绝"
            done("error", current=label)
            return
        done("done")
    except (SubmitStopped, BrowserStopped) as exc:
        _job_log(job_id, "已手动停止")
        done("stopped", current="已停止", error="用户手动停止：" + str(exc))
    except BaseException as exc:  # noqa: BLE001 —— 工作线程不能让异常静默丢失
        _job_log(job_id, f"异常：{type(exc).__name__}: {exc}")
        done("error", current="出错", error=f"{type(exc).__name__}: {exc}")


@app.route("/verification-tools/submit", methods=["POST"])
@login_required
def verification_submit():
    """后台手动提交：粘链接 + 填身份 + 选文件 → 登记任务立刻返回，页面轮询进度。"""
    from handlers.status_commands import parse_vid

    raw = request.form.get("vid", "")
    vid = parse_vid(raw)
    first = (request.form.get("first_name") or "").strip()
    last = (request.form.get("last_name") or "").strip()
    dob = (request.form.get("birth_date") or "").strip()
    email = (request.form.get("email") or "").strip()
    country = (request.form.get("country") or "US").strip().upper()
    school = (request.form.get("school") or "").strip()
    valid = []
    for f in request.files.getlist("files"):
        if not f or not f.filename:
            continue
        name = Path(f.filename).name
        blob = f.read()
        if not blob:
            continue
        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
        valid.append((blob, name, mime))
    submit_form = {"first_name": first, "last_name": last, "birth_date": dob,
                   "email": email, "country": country, "school": school,
                   "show_browser": bool(request.form.get("show_browser")),
                   "mailbox_id": (request.form.get("mailbox_id") or "").strip()}
    show_browser = submit_form["show_browser"]
    mailbox_id = submit_form["mailbox_id"]

    if not vid:
        flash("没认出 verificationId。可贴完整 SheerID 链接或 24 位 id。", "error")
        return redirect(url_for("verification_tools"))
    filled = any((first, last, dob, email, school))
    if filled and not all((first, last, dob, email, school)):
        flash("身份信息请填全：名 / 姓 / 出生日期 / 邮箱 / 大学。", "error")
        return redirect(url_for("verification_tools"))

    job_id = _job_new("submit", 1, {
        "vid": vid, "submit_form": submit_form,
        "files": [{"name": n, "mime": m, "size": len(b)} for b, n, m in valid],
        "want_identity": bool(filled),
        "show_browser": show_browser,
        "mailbox_id": mailbox_id,
    })
    _submit_cancel_event(job_id)  # 提前建好，停止按钮一按就能置位
    threading.Thread(
        target=_run_submit,
        args=(job_id, vid, first, last, dob, email, country, school, valid,
              bool(filled), show_browser, mailbox_id),
        name=f"submit-{job_id}", daemon=True,
    ).start()
    return redirect(url_for("verification_tools", job=job_id))


@app.route("/verification-tools/job/<job_id>")
@login_required
def verification_submit_job(job_id: str):
    """页面轮询用的提交进度接口。"""
    job = _job_snapshot(job_id)
    if not job or job.get("kind") != "submit":
        return jsonify({"ok": False, "state": "missing", "message": "任务已过期，请重新提交"})
    started = job.get("started") or job.get("created") or time.time()
    ended = job.get("ended")
    return jsonify({
        "ok": True,
        "id": job["id"],
        "state": job["state"],
        "current": job["current"],
        "pct": _submit_pct(job),
        "elapsed": round((ended or time.time()) - started, 1),
        "log": job["log"][-8:],
        "errors": job["errors"],
        "result": job.get("result"),
        "meta": job.get("meta") or {},
        "stopped": bool(job["id"] in SUBMIT_STOPS),
    })


@app.route("/verification-tools/stop/<job_id>", methods=["POST"])
@login_required
def verification_submit_stop(job_id: str):
    """手动停止：置取消信号（阶段边界 / 浏览器循环会检查），不设自动超时。"""
    with GEN_JOBS_LOCK:
        SUBMIT_STOPS.add(job_id)
    evt = SUBMIT_CANCELS.get(job_id)
    if evt is not None:
        evt.set()
    _job_log(job_id, "收到手动停止请求")
    _job_update(job_id, current="正在停止…")
    return jsonify({"ok": True, "job": job_id})

def _parse_result(row) -> dict:
    """把 verifications.result 解析成结构化 dict（str(dict) 或 JSON）"""
    raw = row.get("result") or ""
    data = None
    for parser in (
        lambda s: json.loads(s),
        lambda s: ast.literal_eval(s),
        lambda s: json.loads(s.replace("'", '"')),
    ):
        try:
            value = parser(raw)
            if isinstance(value, dict):
                data = value
                break
        except Exception:
            continue
    if data is None:
        return {"_raw": raw, "_parsed": False}
    data["_parsed"] = True
    return data


def _doc_files(verification_id: str):
    if not verification_id:
        return []
    folder = DOCS_DIR / verification_id
    if not folder.is_dir():
        return []
    files = []
    for path in sorted(folder.iterdir()):
        if path.is_file():
            files.append(
                {"name": path.name, "size": path.stat().st_size, "is_image": path.suffix.lower() in PHOTO_EXTS}
            )
    return files


@app.route("/verifications/<int:vid>")
@login_required
def verification_detail(vid: int):
    row = query("SELECT * FROM verifications WHERE id = %s", [vid], one=True)
    if not row:
        abort(404)
    detail = _parse_result(row)
    files = _doc_files(row.get("verification_id") or "")
    reqs = []
    if row.get("verification_id"):
        reqs = [
            r
            for r in _read_request_log()
            if r.get("vid") == row["verification_id"]
        ]
    user = query("SELECT * FROM users WHERE user_id = %s", [row["user_id"]], one=True)
    return render_template(
        "verification_detail.html",
        title=f"验证记录 #{vid}",
        active="verifications",
        row=row,
        detail=detail,
        files=files,
        requests=reqs,
        user=user,
    )


def _safe_child(base: Path, name: str) -> Path:
    """防止路径穿越，只允许读取 base 下的文件"""
    target = (base / name.replace("\\", "/")).resolve()
    base_resolved = base.resolve()
    if base_resolved not in target.parents and target != base_resolved:
        abort(403)
    if not target.is_file():
        abort(404)
    return target


@app.route("/verifications/<int:vid>/docs/<path:name>")
@login_required
def verification_doc(vid: int, name: str):
    row = query("SELECT verification_id FROM verifications WHERE id = %s", [vid], one=True)
    if not row or not row["verification_id"]:
        abort(404)
    target = _safe_child(DOCS_DIR / row["verification_id"], name)
    return send_file(target, as_attachment=request.args.get("download") == "1")


# --------------------------------------------------------------------------
# 生成材料（data/docs/<verificationId>/）
# --------------------------------------------------------------------------
def _safe_dir(base: Path, name: str) -> Path:
    """只允许访问 base 下已存在的子目录，防路径穿越"""
    name = (name or "").replace("\\", "/").strip("/")
    target = (base / name).resolve()
    if base.resolve() not in target.parents:
        abort(403)
    if not target.is_dir():
        abort(404)
    return target


def _docs_entries():
    if not DOCS_DIR.is_dir():
        return []
    entries = []
    for folder in DOCS_DIR.iterdir():
        if not folder.is_dir():
            continue
        files = [p for p in folder.iterdir() if p.is_file()]
        images = [p for p in files if p.suffix.lower() in PHOTO_EXTS]
        entries.append(
            {
                "name": folder.name,
                "files": len(files),
                "images": len(images),
                "size": sum(p.stat().st_size for p in files),
                "mtime": datetime.fromtimestamp(folder.stat().st_mtime),
                "thumb": sorted(images)[0].name if images else None,
                "file_list": [
                    {
                        "name": p.name,
                        "size": p.stat().st_size,
                        "is_image": p.suffix.lower() in PHOTO_EXTS,
                        "is_pdf": p.suffix.lower() == ".pdf",
                    }
                    for p in sorted(files)
                ],
            }
        )
    entries.sort(key=lambda e: e["mtime"], reverse=True)
    return entries


@app.route("/docs")
@login_required
def docs_page():
    q = (request.args.get("q") or "").strip().lower()
    entries = _docs_entries()
    if q:
        entries = [e for e in entries if q in e["name"].lower()]
    return render_template(
        "docs.html",
        title="生成材料",
        active="docs",
        entries=entries,
        q=q,
        total_size=sum(e["size"] for e in entries),
        total_files=sum(e["files"] for e in entries),
    )


@app.route("/docs/<path:name>")
@login_required
def docs_detail(name: str):
    folder = _safe_dir(DOCS_DIR, name)
    files = []
    for p in sorted(folder.iterdir()):
        if p.is_file():
            files.append(
                {
                    "name": p.name,
                    "size": p.stat().st_size,
                    "is_image": p.suffix.lower() in PHOTO_EXTS,
                    "is_pdf": p.suffix.lower() == ".pdf",
                }
            )
    return render_template(
        "docs_detail.html",
        title=f"材料 {folder.name}",
        active="docs",
        name=folder.name,
        files=files,
        mtime=datetime.fromtimestamp(folder.stat().st_mtime),
    )


@app.route("/docs/file/<path:name>")
@login_required
def docs_file(name: str):
    name = (name or "").replace("\\", "/").strip("/")
    if "/" not in name:
        abort(404)
    folder_name, filename = name.split("/", 1)
    folder = _safe_dir(DOCS_DIR, folder_name)
    target = _safe_child(folder, filename)
    return send_file(target, as_attachment=request.args.get("download") == "1")


@app.route("/docs/delete", methods=["POST"])
@login_required
def docs_delete():
    name = request.form.get("name", "")
    folder = _safe_dir(DOCS_DIR, name)
    shutil.rmtree(folder, ignore_errors=True)
    flash(f"已删除材料目录 {folder.name}", "ok")
    return redirect(url_for("docs_page"))


@app.route("/docs/zip/<path:name>")
@login_required
def docs_zip(name: str):
    folder = _safe_dir(DOCS_DIR, name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(folder).as_posix())
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{folder.name}.zip",
    )


# --------------------------------------------------------------------------
# 学校信息（数据源 onestudent/config.py，只读）
# --------------------------------------------------------------------------
REGION_LABELS = {"US": "美区", "JP": "日本", "IN": "印度"}


def _onestudent_config():
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    from onestudent import config as onestudent_config

    return onestudent_config


def _region_stats():
    oc = _onestudent_config()
    regions = getattr(oc, "REGIONS", {}) or {}
    stats_rows = []
    for code, pool in regions.items():
        us_count = sum(1 for u in pool if str(u.get("domain", "")).lower().endswith((".edu", ".us")))
        stats_rows.append(
            {
                "code": code,
                "label": REGION_LABELS.get(code, code),
                "total": len(pool),
                "us": us_count,
            }
        )
    return stats_rows


def _school_rows(region: str):
    oc = _onestudent_config()
    pool = oc.get_universities(region)
    rows = []
    for s in pool:
        primary = s.get("primary_color") or (0, 0, 0)
        secondary = s.get("secondary_color") or (255, 255, 255)
        domain = str(s.get("domain", ""))
        rows.append(
            {
                "name": s.get("name", ""),
                "aliases": s.get("aliases") or [],
                "domain": domain,
                "portal": s.get("portal_name", ""),
                "id_format": s.get("id_format", ""),
                "id": s.get("id"),
                "weight": s.get("weight", 1),
                "primary": "#%02x%02x%02x" % tuple(primary),
                "secondary": "#%02x%02x%02x" % tuple(secondary),
                "us": domain.lower().endswith((".edu", ".us")),
            }
        )
    return rows


@app.route("/schools")
@login_required
def schools():
    regions = _region_stats()
    codes = [r["code"] for r in regions] or ["US"]
    region = (request.args.get("region") or codes[0]).upper()
    if region not in codes:
        region = codes[0]
    q = (request.args.get("q") or "").strip().lower()
    rows = _school_rows(region)
    if q:
        rows = [
            r
            for r in rows
            if q in r["name"].lower()
            or q in r["domain"].lower()
            or any(q in a.lower() for a in r["aliases"])
        ]
    return render_template(
        "schools.html",
        title="学校信息",
        active="schools",
        regions=regions,
        region=region,
        region_label=REGION_LABELS.get(region, region),
        rows=rows,
        q=q,
    )


# --------------------------------------------------------------------------
# 材料模板（用示例身份实时生成 4 份材料预览）
# --------------------------------------------------------------------------
TEMPLATE_DIR = BASE_DIR / "data" / "template_previews"
GENERATOR_FILES = [
    BASE_DIR / "onestudent" / "img_generator.py",
    BASE_DIR / "onestudent" / "jp_documents.py",
    BASE_DIR / "onestudent" / "student_info.py",
    BASE_DIR / "onestudent" / "config.py",
]

TEMPLATE_SAMPLES = {
    "US": {
        "first_name": "Michael",
        "last_name": "Chen",
        "birth_date": "2005-03-14",
        "email": "student.demo@example.edu",
        "student_id": "30481726",
        "school": "Princeton University",
    },
    "JP": {
        "first_name": "陽菜",
        "last_name": "佐藤",
        "birth_date": "2000-08-27",
        "email": "student.demo@example.jp",
        "student_id": "159667390",
        "school": "立命館大学",
    },
    "IN": {
        "first_name": "Aarav",
        "last_name": "Sharma",
        "birth_date": "2004-06-11",
        "email": "aarav.sharma.demo@iitb.ac.in",
        "student_id": "22B4510236",
        "school": "Indian Institute of Technology Bombay",
    },
}

TEMPLATE_REQUIREMENTS = [
    ("name", "全名", "与学校记录一致的完整姓名"),
    ("institution", "学校名称", "全称或缩写，或学校 logo"),
    ("enrollment", "在读证明", "当前在读状态 / 当前学期"),
    ("dates", "日期", "当前学年或学期日期，或 90 天内签发日期"),
]

# 两条线（美国 / 日本）共用这一套模板卡片。同一个身份在两条线上产出的
# 文件主干相同、扩展名可能不同（成绩单：美国 .png、日本 .pdf），所以卡片
# 一律按文件名主干配对，标题给中英/日双语，不在卡片里写死扩展名。
TEMPLATE_SPECS = [
    {
        "file": "tuition_receipt.pdf",
        "title": "学费收据 / 領収書 Tuition Receipt",
        "desc": "学费发票：费用明细、付款日期、报名状态、学期起止日期。PDF，最先上传。",
        "covers": ["全名", "学校全称", "学期日期 / 签发日期"],
        "flags": ["name", "institution", "enrollment", "dates"],
    },
    {
        "file": "enrollment_verification.pdf",
        "title": "在读证明 / 在学証明書 Enrollment Letter",
        "desc": "逐条命中 SheerID 三项审核要求：全名、双语校名、在读状态、学年/学期/学期起止/签发日期。",
        "covers": ["全名", "双语校名", "在读证明 + 日期"],
        "flags": ["name", "institution", "enrollment", "dates"],
        "key": True,
    },
    {
        "file": "academic_transcript.png",
        "title": "成绩单 / 成績証明書 Academic Transcript",
        "desc": "官方成绩单：学生信息、当前学期课程、学分/単位数、GPA、在读状态与学期起止日期。",
        "covers": ["全名", "学校全称", "学期日期"],
        "flags": ["name", "institution", "enrollment", "dates"],
    },
    {
        "file": "student_id_card.png",
        "title": "学生证 / 学生証 Student ID Card",
        "desc": "校园卡样式：照片位、学号/学籍番号、有效期、英文校名、条形码。",
        "covers": ["全名", "学校名（中英）", "有效期日期"],
        "flags": ["name", "institution", "dates"],
    },
]


def _doc_stem(name: str) -> str:
    """`academic_transcript.png` → `academic_transcript`。

    两条线共用同一套模板卡片，但同一个「成绩单」在美国线是 PNG、在日本线是
    经 reportlab 直出的 PDF（academic_transcript.pdf）。所以卡片与产物之间
    按**文件名主干**配对，扩展名不参与比较 —— 否则日本页的成绩单卡永远显示
    「缺失」，而文件其实早就生成了。
    """
    return Path(str(name or "")).stem


def _template_specs(_region: str = "") -> list:
    """两条线共用同一套模板：卡片按 stem 匹配产物，不区分扩展名。"""
    return TEMPLATE_SPECS


def _template_dir(region: str) -> Path:
    return TEMPLATE_DIR / region


def _pdf_preview(pdf_path: Path, out_path: Path) -> bool:
    """把 PDF 首页的嵌入图片导出为 PNG，作为后台预览图。"""
    try:
        from pypdf import PdfReader
        from PIL import Image

        reader = PdfReader(str(pdf_path))
        images = reader.pages[0].images
        if not images:
            return False
        img = Image.open(io.BytesIO(images[0].data))
        img.convert("RGB").save(out_path, "PNG")
        return True
    except Exception:
        return False


def _template_stale(region: str) -> bool:
    meta = _template_dir(region) / "meta.json"
    if not meta.is_file():
        return True
    try:
        payload = json.loads(meta.read_text(encoding="utf-8"))
    except Exception:
        return True
    # 卡片与产物按文件名主干配对：同一个「成绩单」美国线是 .png、日本线是 .pdf，
    # 扩展名不参与比较，否则日本页会一直挂着一张「缺失」卡而文件其实早有了。
    want = sorted(_doc_stem(s["file"]) for s in _template_specs(region))
    have = sorted(_doc_stem(d.get("file")) for d in (payload.get("documents") or []))
    if want != have:
        return True
    meta_mtime = meta.stat().st_mtime
    return any(p.is_file() and p.stat().st_mtime > meta_mtime for p in GENERATOR_FILES)


def _build_template_previews(region: str) -> dict:
    oc = _onestudent_config()
    from onestudent.img_generator import generate_all_documents
    from onestudent.student_info import create_student_info

    sample = TEMPLATE_SAMPLES.get(region, TEMPLATE_SAMPLES["US"])
    pool = oc.get_universities(region)
    org = next((u for u in pool if u.get("name") == sample["school"]), pool[0])

    out_dir = _template_dir(region)
    if out_dir.is_dir():
        shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    student = create_student_info(
        first_name=sample["first_name"],
        last_name=sample["last_name"],
        birth_date=sample["birth_date"],
        university_config=org,
    )
    student.student_id = sample["student_id"]
    student.email = sample["email"]

    documents = []
    for data, filename, mime in generate_all_documents(student):
        path = out_dir / filename
        path.write_bytes(data)
        preview = filename
        if filename.lower().endswith(".pdf"):
            preview = filename[:-4] + "_preview.png"
            _pdf_preview(path, out_dir / preview)
        documents.append(
            {
                "file": filename,
                "mime": mime,
                "size": len(data),
                "preview": preview if (out_dir / preview).is_file() else None,
            }
        )

    meta = {
        "region": region,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "student": {
            "name": student.full_name,
            "student_id": student.student_id,
            "school": student.school_name,
            "birth_date": student.birth_date,
            "email": student.email,
            "semester": student.semester,
            "year": student.year,
            "academic_year": student.academic_year,
        },
        "school": {"name": org.get("name", ""), "domain": org.get("domain", ""),
                   "portal": org.get("portal_name", "")},
        "documents": documents,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def _template_meta(region: str) -> dict:
    if _template_stale(region):
        return _build_template_previews(region)
    try:
        return json.loads((_template_dir(region) / "meta.json").read_text(encoding="utf-8"))
    except Exception:
        return _build_template_previews(region)


@app.route("/templates")
@login_required
def doc_templates():
    regions = _region_stats()
    codes = [r["code"] for r in regions] or ["US"]
    region = (request.args.get("region") or codes[0]).upper()
    if region not in codes:
        region = codes[0]
    error = None
    meta = None
    try:
        meta = _template_meta(region)
    except Exception as exc:  # 生成失败不影响页面其他部分
        error = f"生成模板预览失败: {exc}"
    docs_by_stem = {_doc_stem(d.get("file")): d for d in (meta or {}).get("documents", [])}
    specs = _template_specs(region)
    items = []
    for spec in specs:
        item = dict(spec)
        info = docs_by_stem.get(_doc_stem(spec["file"]), {})
        item["size"] = info.get("size", 0)
        item["preview"] = info.get("preview")
        item["exists"] = bool(info)
        # 卡片上显示/下载用**真实产物文件名**：同一个卡片在日本线要指向
        # academic_transcript.pdf，而不是美国线模板里的 academic_transcript.png。
        if info.get("file"):
            item["file"] = info["file"]
        items.append(item)
    return render_template(
        "templates.html",
        title="材料模板",
        active="templates",
        regions=regions,
        region=region,
        region_label=REGION_LABELS.get(region, region),
        meta=meta,
        items=items,
        requirements=TEMPLATE_REQUIREMENTS,
        error=error,
    )


@app.route("/templates/regenerate", methods=["POST"])
@login_required
def templates_regenerate():
    region = (request.form.get("region") or "US").upper()
    shutil.rmtree(_template_dir(region), ignore_errors=True)
    flash(f"已重新生成 {REGION_LABELS.get(region, region)} 模板预览", "ok")
    return redirect(url_for("doc_templates", region=region))


@app.route("/templates/file/<path:name>")
@login_required
def templates_file(name: str):
    name = (name or "").replace("\\", "/").strip("/")
    if "/" not in name:
        abort(404)
    region, filename = name.split("/", 1)
    if region not in ("US", "JP"):
        abort(404)
    target = _safe_child(_template_dir(region), filename)
    return send_file(target, as_attachment=request.args.get("download") == "1")


# --------------------------------------------------------------------------
# 请求日志（logs/sherid_requests.jsonl）
# --------------------------------------------------------------------------
def _read_request_log(max_lines: int = 4000):
    if not REQ_LOG.is_file():
        return []
    try:
        size = REQ_LOG.stat().st_size
        with open(REQ_LOG, "rb") as f:
            f.seek(max(0, size - 512 * 1024))
            text = f.read().decode("utf-8", errors="replace")
    except Exception:
        return []
    rows = []
    for line in text.splitlines()[-max_lines:]:
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    rows.reverse()
    return rows


@app.route("/requests")
@login_required
def requests_page():
    q = (request.args.get("q") or "").strip()
    only_error = request.args.get("only") == "error"
    rows = _read_request_log()
    total = len(rows)
    errors = sum(1 for r in rows if r.get("status", 0) == -1 or r.get("status", 200) >= 400)
    if only_error:
        rows = [r for r in rows if r.get("status", 0) == -1 or r.get("status", 200) >= 400]
    if q:
        ql = q.lower()
        rows = [
            r
            for r in rows
            if ql in str(r.get("endpoint", "")).lower()
            or ql in str(r.get("vid", "")).lower()
            or ql in str(r.get("method", "")).lower()
        ]
    rows = rows[:REQUEST_LOG_MAX]
    return render_template(
        "requests.html",
        title="请求日志",
        active="requests",
        rows=rows,
        q=q,
        only_error=only_error,
        total=total,
        errors=errors,
    )



# --------------------------------------------------------------------------
# 照片池
# --------------------------------------------------------------------------
def list_photos():
    if not PHOTO_DIR.is_dir():
        return []
    return sorted(
        p for p in PHOTO_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in PHOTO_EXTS
    )


def list_docs_dirs():
    if not DOCS_DIR.is_dir():
        return []
    return [p for p in DOCS_DIR.iterdir() if p.is_dir()]


@app.route("/photos")
@login_required
def photos():
    items = [
        {"name": p.name, "size": p.stat().st_size}
        for p in list_photos()
    ]
    return render_template(
        "photos.html", title="照片池", active="photos", photos=items
    )


@app.route("/photos/upload", methods=["POST"])
@login_required
def photo_upload():
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    saved = 0
    skipped = 0
    for f in request.files.getlist("photos"):
        if not f or not f.filename:
            continue
        suffix = Path(f.filename).suffix.lower()
        if suffix not in PHOTO_EXTS:
            # 根据 content-type 兜底
            suffix = ".png" if f.mimetype == "image/png" else ".jpg"
            if f.mimetype not in ("image/jpeg", "image/png"):
                skipped += 1
                continue
        name = f"photo_{datetime.now():%Y%m%d_%H%M%S}_{secrets.token_hex(3)}{suffix}"
        f.save(PHOTO_DIR / name)
        saved += 1

    if saved:
        flash(f"已上传 {saved} 张照片", "ok")
    if skipped:
        flash(f"跳过 {skipped} 个非图片文件", "error")
    if not saved and not skipped:
        flash("没有选择文件", "error")
    return redirect(url_for("photos"))


@app.route("/photos/delete", methods=["POST"])
@login_required
def photo_delete():
    name = request.form.get("name", "")
    target = _safe_child(PHOTO_DIR, name)
    target.unlink()
    flash(f"已删除 {name}", "ok")
    return redirect(url_for("photos"))


@app.route("/photos/file/<path:name>")
@login_required
def photo_file(name: str):
    return send_file(_safe_child(PHOTO_DIR, name))


# --------------------------------------------------------------------------
# 卡密
# --------------------------------------------------------------------------
@app.route("/keys")
@login_required
def keys():
    rows = query("SELECT * FROM card_keys ORDER BY id DESC LIMIT 200")
    return render_template("keys.html", title="卡密管理", active="keys", rows=rows)


@app.route("/keys/create", methods=["POST"])
@login_required
def keys_create():
    try:
        balance = int(request.form.get("balance", "1"))
        max_uses = max(1, int(request.form.get("max_uses", "1")))
        expire_days = int(request.form.get("expire_days", "0") or 0)
        count = min(50, max(1, int(request.form.get("count", "1") or 1)))
    except ValueError:
        flash("参数必须是数字", "error")
        return redirect(url_for("keys"))

    custom = (request.form.get("key_code") or "").strip()
    if custom and count > 1:
        flash("自定义卡密只能一次生成 1 张", "error")
        return redirect(url_for("keys"))

    expire_at = None
    if expire_days > 0:
        expire_at = datetime.now().replace(microsecond=0)
        from datetime import timedelta

        expire_at = expire_at + timedelta(days=expire_days)

    made, failed = 0, 0
    for i in range(count):
        code = custom or f"SCH-{secrets.token_hex(4).upper()}"
        try:
            execute(
                "INSERT INTO card_keys (key_code, balance, max_uses, current_uses, "
                "created_by, created_at, expire_at) VALUES (%s,%s,%s,0,%s,NOW(),%s)",
                [code, balance, max_uses, ADMIN_USER_ID, expire_at],
            )
            made += 1
        except pymysql.err.IntegrityError:
            failed += 1

    if made:
        flash(f"已生成 {made} 张卡密（每张 {balance} 积分）", "ok")
    if failed:
        flash(f"{failed} 张卡密重复，已跳过", "error")
    return redirect(url_for("keys"))


# --------------------------------------------------------------------------
# 运行日志
# --------------------------------------------------------------------------
# 日志里可能残留 Telegram 的请求 URL（https://api.telegram.org/bot<TOKEN>/...）
# 以及各类 Bearer/token= 形式的凭据。后台页面是共享的，展示前统一打码。
_SECRET_PATTERNS = (
    (re.compile(r"(api\.telegram\.org/bot)([A-Za-z0-9:_-]{20,})"), r"\1<BOT_TOKEN>"),
    (re.compile(r"(bot)(\d{6,12}:[A-Za-z0-9_-]{25,})"), r"\1<BOT_TOKEN>"),
    (re.compile(r"(?i)(bearer\s+)([A-Za-z0-9._-]{20,})"), r"\1<REDACTED>"),
    (re.compile(r"(?i)((?:token|api[_-]?key|password|secret)=)([^\s&\"']{8,})"), r"\1<REDACTED>"),
)


def _redact(text: str) -> str:
    for pattern, repl in _SECRET_PATTERNS:
        text = pattern.sub(repl, text)
    return text


def tail_log(max_lines: int = LOG_LINES):
    if not LOG_FILE.is_file():
        return []
    try:
        with open(LOG_FILE, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            offset = max(0, size - 256 * 1024)
            f.seek(offset)
            raw = f.read()
    except Exception as e:
        return [f"[读取日志失败] {e}"]
    # PowerShell 的 `>` 重定向默认写 UTF-16LE，直接按 UTF-8 解会全是乱码和空字符
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    text = text.replace("\x00", "")
    lines = text.splitlines()[-max_lines:]
    return [_redact(line) for line in lines]


@app.route("/logs")
@login_required
def logs():
    keyword = (request.args.get("q") or "").strip()
    lines = tail_log()
    if keyword:
        lines = [ln for ln in lines if keyword in ln]
    return render_template(
        "logs.html",
        title="运行日志",
        active="logs",
        lines=lines,
        q=keyword,
    )


# --------------------------------------------------------------------------
# 校方模板库 — 以各校官网公布的签发规则建模
# --------------------------------------------------------------------------
SEAL_CACHE_DIR = BASE_DIR / "admin_web" / "static" / "generated" / "seals"

ISSUANCE_LABELS = {
    "self_service_pdf": ("自助打印 PDF", "ok"),
    "nsc": ("第三方机构签发", "bad"),
    "registrar_sealed": ("教务处签发", ""),
}

SEAL_LABELS = {
    "none": "无需印章",
    "ink": "红色印泥章",
    "embossed": "钢印 embossed",
    "foil": "烫金 foil",
}


def _university_registry():
    """Import the registry, making sure the project root is importable."""
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    from utils import university_registry
    return university_registry


def _seal_preview(ureg, spec, force: bool = False):
    """Render one school's seal in its own brand ink and cache it under static/.

    Returns (relative static path, error text). The seal is a *specification
    preview*: it shows what the institution's mark looks like at document scale,
    rendered by the same code the generator uses, so the page cannot drift away
    from the pipeline.
    """
    rel = f"generated/seals/{spec.key}.png"
    out = SEAL_CACHE_DIR / f"{spec.key}.png"
    try:
        src_mtime = Path(ureg.__file__).stat().st_mtime
        if not force and out.is_file() and out.stat().st_mtime >= src_mtime:
            return rel, ""
        from PIL import Image

        from utils.seal import render_institutional_seal

        seal = render_institutional_seal(
            spec.legal_name.upper(),
            spec.short_name.upper(),
            spec.seal_initial,
            diameter=400,
            ink_rgb=ureg.seal_ink_rgb(spec.key),
            wear=0.30,
            seed=abs(hash(spec.key)) % 65536,
        )
        SEAL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        canvas = Image.new("RGBA", (440, 440), (252, 251, 248, 255))
        canvas.alpha_composite(seal, ((440 - seal.width) // 2, (440 - seal.height) // 2))
        canvas.convert("RGB").save(out, "PNG")
    except Exception as exc:                       # noqa: BLE001 - surfaced in the page
        return rel, f"{spec.key}: {exc}"
    return rel, ""


@app.route("/template-library")
@login_required
def template_library():
    error = ""
    schools = []
    try:
        ureg = _university_registry()
    except Exception as exc:                       # noqa: BLE001
        return render_template(
            "template_library.html",
            title="校方模板库",
            active="template-library",
            error=f"加载 utils/university_registry.py 失败: {exc}",
            schools=[],
            stats={"schools": 0, "sourced": 0, "documents": 0,
                   "sealed_documents": 0, "no_seal": 0},
            seal_version=0,
        )

    force = request.args.get("refresh") == "1"
    seal_errors = []
    for key in ureg.all_keys():
        spec = ureg.UNIVERSITIES[key]
        seal_file, seal_err = _seal_preview(ureg, spec, force=force)
        if seal_err:
            seal_errors.append(seal_err)
        docs = []
        for d in spec.documents:
            label, badge = ISSUANCE_LABELS.get(d.issuance, (d.issuance, ""))
            docs.append({
                "key": d.key,
                "title": d.title,
                "issuance_label": label,
                "issuance_badge": badge,
                "seal": d.seal != "none",
                "seal_label": SEAL_LABELS.get(d.seal, d.seal),
                "fields": ", ".join(d.fields),
                "notes": d.notes,
            })
        issuance = spec.documents[0].issuance if spec.documents else ""
        label, badge = ISSUANCE_LABELS.get(issuance, ("未采集", "bad"))
        schools.append({
            "key": spec.key,
            "short_name": spec.short_name,
            "legal_name": spec.legal_name,
            "domain": spec.domain,
            "registrar_office": spec.registrar_office,
            "mailing_address": spec.mailing_address,
            "portal_name": spec.portal_name,
            "portal_url": spec.portal_url,
            "student_id_regex": spec.student_id_regex,
            "student_id_example": spec.student_id_example,
            "email_pattern": spec.email_pattern,
            "primary_name": spec.primary.name,
            "primary_hex": spec.primary.hex,
            "primary_pantone": spec.primary.pantone or "",
            "secondary_name": spec.secondary.name,
            "secondary_hex": spec.secondary.hex,
            "sources": list(spec.sources),
            "unverified": list(spec.unverified),
            "docs": docs,
            "issuance_label": label,
            "issuance_badge": badge,
            "seal_file": seal_file,
        })

    if seal_errors:
        error = "部分印章预览渲染失败: " + "; ".join(seal_errors)

    cov = ureg.coverage_summary()
    stats = dict(cov)
    stats["no_seal"] = cov["documents"] - cov["sealed_documents"]
    try:
        seal_version = int(Path(ureg.__file__).stat().st_mtime)
    except OSError:
        seal_version = 0

    return render_template(
        "template_library.html",
        title="校方模板库",
        active="template-library",
        schools=schools,
        stats=stats,
        error=error,
        seal_version=seal_version,
    )


@app.post("/template-library/regenerate")
@login_required
def template_library_regenerate():
    csrf_protect()
    flash("已重新渲染全部印章预览", "ok")
    return redirect(url_for("template_library", refresh=1))


# --------------------------------------------------------------------------
# 材料生成器 — 在后台直接渲染一套材料，不用走机器人、不用下单
# --------------------------------------------------------------------------
GEN_DIR = BASE_DIR / "admin_web" / "static" / "generated" / "packs"

US_DOCS = [
    ("student_id_card", "学生证 PNG", "png"),
    ("class_schedule", "课表 PNG", "png"),
    ("enrollment_verification", "在读证明 PDF", "pdf"),
    ("tuition_receipt", "学费回执 PDF", "pdf"),
]

JP_DOCS = [
    ("student_id_card", "学生証 PNG", "png"),
    ("enrollment_verification", "在学証明書 PDF", "pdf"),
    ("academic_transcript", "成績証明書（成績単） PDF", "pdf"),
    ("tuition_receipt", "領収書 PDF", "pdf"),
]

IN_DOCS = [
    ("student_id_card", "学生证 PNG", "png"),
    ("enrollment_verification", "Bonafide 在读证明 PDF", "pdf"),
    ("academic_transcript", "Grade Card 成绩单 PDF", "pdf"),
    ("tuition_receipt", "Fee Receipt 缴费单 PDF", "pdf"),
]


def _tools_path():
    """tools/ 里放着 make_pack_for_order.py（身份派生与物料渲染的唯一真源）。"""
    tools = BASE_DIR / "tools"
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    return tools


def _generator_schools():
    """生成器固定只面向哈萨克斯坦 Al-Farabi Kazakh National University。"""
    return [("Al-Farabi Kazakh National University",
             "Al-Farabi Kazakh National University — 哈萨克斯坦", "kz")]


def _sniff_ext(blob: bytes, default: str = "png") -> str:
    """按魔数判断真实格式。

    教训：早先把 generate_image() 的 PNG 直接写成 `enrollment_verification.pdf`，
    磁盘上是「PNG 内容 + .pdf 后缀」，浏览器按 PDF 打开就是白屏/报错。
    扩展名必须跟着内容走，不能跟着愿望走。
    """
    if blob[:5] == b"%PDF-":
        return "pdf"
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if blob[:2] == b"\xff\xd8":
        return "jpg"
    return default


def _write_doc(outdir: Path, stem: str, blob: bytes, want_ext: str) -> Path:
    """写文件并按魔数修正扩展名；want_ext 和实际不符时以实际为准并记录。"""
    real = _sniff_ext(blob, want_ext)
    p = outdir / f"{stem}.{real}"
    p.write_bytes(blob)
    if real != want_ext:
        app.logger.warning("%s 期望 %s，实际生成 %s，已按实际命名", stem, want_ext, real)
    return p


def _render_one(kind: str, school: str, ident: dict, doc_key: str, outdir: Path) -> Path:
    """渲染单个文档。每个分支都用项目里已有的生成器，不另写一套。"""
    if kind in ("jp", "in"):
        raise RuntimeError(f"{kind.upper()} 走 render_pack_{kind}")  # 由调用方处理

    # 照片池：同一份材料里所有文档贴同一张脸（按 seed 稳定选图）。
    # 原来这个函数根本不碰 data/photos/，用户在 /photos 上传照片后生成的
    # 学生证 / 课表 / 在读证明里都没有照片 —— 就是这个原因。
    from utils.photo_pool import pick_photo
    _photo = pick_photo(str(ident.get("seed") or ident.get("student_id") or ""))

    if doc_key == "student_id_card":
        from utils.student_card import render_student_card
        img = render_student_card(
            university_key=ident["school"], first=ident["first"], last=ident["last"],
            student_id=ident["student_id"], program=ident["major"],
            term=ident["term_label"], valid_thru=ident["valid_thru"],
            photo=str(_photo) if _photo else None,
            seed=int(ident["seed"]))
        p = outdir / "student_id_card.png"
        img.save(p)
        return p

    if doc_key == "class_schedule":
        from one.img_generator import DocumentType, generate_image
        blob = generate_image(ident["first"], ident["last"],
                              doc_type=DocumentType.CLASS_SCHEDULE,
                              university_key=ident["school"], identity=ident,
                              photo=_photo)
        return _write_doc(outdir, "class_schedule", blob, "png")

    if doc_key == "enrollment_verification":
        # 真出 PDF：generate_image 只返回 PNG，早先直接改后缀导致文件打不开
        from one.img_generator import DocumentType, generate_pdf
        blob = generate_pdf(ident["first"], ident["last"],
                            doc_type=DocumentType.ENROLLMENT_VERIFICATION,
                            university_key=ident["school"], identity=ident,
                            photo=_photo)
        return _write_doc(outdir, "enrollment_verification", blob, "pdf")

    if doc_key == "tuition_receipt":
        from utils.touchnet_receipt import render
        rng = random.Random(int(ident["seed"]) ^ 0x5EED)
        pay = datetime(int(str(ident["term_label"]).split()[-1]),
                       rng.choice([8, 9, 1]), rng.randint(10, 26), 10, 41)
        p = outdir / "tuition_receipt.pdf"
        render(p, university_key=ident["school"],
               student_name=f"{ident['first']} {ident['last']}",
               student_email=ident["email"], amount=26599.00,
               payment_date=pay, print_time=pay,
               account_last4=f"{rng.randint(1000, 9999)}")
        return p

    raise RuntimeError(f"未知文档类型: {doc_key}")


# ── 生成任务（后台线程 + 轮询进度） ─────────────────────────────────────────
# 生成一份材料要起 Chromium 截图 + 加噪声，单份 2–8 秒，四份就半分钟。原来 POST 里
# 同步跑完才返回，浏览器在此期间白屏、看不出任何反应。改成：POST 只登记任务并立刻
# 302，页面带 ?job= 轮询 /generator/job/<id> 显示进度，跑完再整页刷新出结果。
GEN_JOBS: "dict[str, dict]" = {}
GEN_JOBS_LOCK = threading.Lock()
GEN_JOB_TTL = 3600          # 秒；跑完的任务留一小时供刷新查看，之后回收
GEN_JOB_MAX = 300           # 秒；超过这个时长还 running 就判定卡死，不再让页面空转
SUBMIT_STOPS: "set[str]" = set()   # 手动提交任务：用户点了"停止"的 job id
SUBMIT_CANCELS: "dict[str, threading.Event]" = {}  # job_id → 取消信号（传给浏览器/上传循环）

# 手动提交是用户主动发起的不可逆操作：不设自动超时，只认手动停止。
# 协流式取消：工作线程在阶段边界检查这个标志；浏览器阶段由 watcher 取消 asyncio task。
def _submit_stop_requested(job_id: str) -> bool:
    with GEN_JOBS_LOCK:
        return job_id in SUBMIT_STOPS


def _submit_cancel_event(job_id: str) -> "threading.Event":
    with GEN_JOBS_LOCK:
        evt = SUBMIT_CANCELS.get(job_id)
        if evt is None:
            evt = threading.Event()
            SUBMIT_CANCELS[job_id] = evt
        return evt


def _submit_check_stop(job_id: "str | None") -> None:
    if job_id and _submit_stop_requested(job_id):
        raise SubmitStopped("用户手动停止")


class SubmitStopped(Exception):
    """手动提交被用户停止（正常中止，不是失败）。"""


def _job_new(kind: str, total: int, meta: dict) -> str:
    job_id = secrets.token_hex(6)
    now = time.time()
    with GEN_JOBS_LOCK:
        for key, val in list(GEN_JOBS.items()):
            if now - val.get("created", now) > GEN_JOB_TTL:
                GEN_JOBS.pop(key, None)
        GEN_JOBS[job_id] = {
            "id": job_id, "state": "running", "created": now, "started": now,
            "ended": None, "kind": kind, "meta": meta, "total": max(total, 1),
            "done": 0, "current": "准备中", "log": [], "files": [], "errors": [],
            "identity": None, "run": "",
        }
    return job_id


def _job_update(job_id: str, **kw) -> None:
    with GEN_JOBS_LOCK:
        job = GEN_JOBS.get(job_id)
        if job:
            job.update(kw)


def _job_log(job_id: str, msg: str) -> None:
    with GEN_JOBS_LOCK:
        job = GEN_JOBS.get(job_id)
        if job:
            job["log"].append(f"{time.strftime('%H:%M:%S')} {msg}")
            del job["log"][:-80]


def _job_snapshot(job_id: str):
    with GEN_JOBS_LOCK:
        job = GEN_JOBS.get(job_id)
        if not job:
            return None
        # 看门狗：卡在 running 超过 GEN_JOB_MAX 就直接判失败，页面不再无限转圈。
        # 手动提交（kind=submit）例外：用户明确要求不设超时，只认手动停止。
        if job["state"] == "running" and job.get("kind") != "submit":
            started = job.get("started") or job.get("created") or time.time()
            if time.time() - started > GEN_JOB_MAX:
                job["state"] = "error"
                job["ended"] = time.time()
                job["current"] = "超时"
                job["errors"] = list(job.get("errors") or []) + [
                    f"Timeout: 超过 {GEN_JOB_MAX}s 未完成，已中止（数据没生成完，请重试）"]
        return dict(job)


def _static_url(rel: Path) -> str:
    """把相对 static 的路径转成 URL。

    注意：_files_payload 是在**后台线程**里跑的，没有 request context，
    调 url_for() 会抛 `RuntimeError: Attempted to generate a URL outside of a
    request context`（第一版就是这么整份预览变空的）。所以这里手工拼路径。
    """
    return "/".join((app.static_url_path or "/static").rstrip("/").split("/") +
                    str(rel).replace("\\", "/").split("/"))


def _files_payload(paths) -> list:
    """把生成出来的文件转成页面能直接用的 {name,kb,url,preview,ext}。"""
    out = []
    static_root = (BASE_DIR / "admin_web" / "static").resolve()
    for p in paths:
        try:
            rel = p.resolve().relative_to(static_root)
            prev = _doc_preview(p)
            prev_url = ""
            if prev is not None:
                try:
                    prev_url = _static_url(prev.resolve().relative_to(static_root))
                except Exception:                       # noqa: BLE001
                    prev_url = ""
            out.append({
                "name": p.name,
                "kb": round(p.stat().st_size / 1024, 1),
                "url": _static_url(rel),
                "preview": prev_url,
                "ext": p.suffix.lstrip(".").upper(),
            })
        except Exception:                               # noqa: BLE001
            out.append({"name": p.name, "kb": 0, "url": "", "preview": "",
                        "ext": p.suffix.lstrip(".").upper()})
    return out


# 哈萨克斯坦线：只用 Al-Farabi 在读证明 PNG（其余模板一律不生成）。
KZ_DOCS = [
    ("al_farabi_certificate", "Al-Farabi 在读证明 PNG", "png"),
]

_DOC_LABELS = {key: label for key, label, _ext in US_DOCS}
_DOC_LABELS.update({key: label for key, label, _ext in JP_DOCS})
_DOC_LABELS.update({key: label for key, label, _ext in IN_DOCS})
_DOC_LABELS.update({key: label for key, label, _ext in KZ_DOCS})

_KIND_DOCS = {"us": US_DOCS, "jp": JP_DOCS, "in": IN_DOCS, "kz": KZ_DOCS}
_KIND_SHORT = {"us": "美国", "jp": "日本", "in": "印度", "kz": "哈萨克斯坦"}

_KIND_LABELS = {
    "us": "美国线（学生证 / 课表 / 证明 / 回执）",
    "jp": "日本线（学生証 / 在学証明書 / 成績証明書 / 領収書）",
    "in": "印度线（学生证 / Bonafide / Grade Card / Fee Receipt）",
    "kz": "哈萨克斯坦线（Al-Farabi Kazakh National University 在读证明）",
}


def _run_generation(job_id: str, kind: str, school: str, docs: list,
                    seed_text: str, first: str, last: str, dob: str,
                    template_ids: "list[str] | None" = None,
                    email: str = "") -> None:
    """在工作线程里真正干活，全程把进度写进 GEN_JOBS[job_id]。"""
    results, errors = [], []
    try:
        _tools_path()
        import make_pack_for_order as mk

        # 留空种子＝每次都不同：秒级时间戳在快速连点/自动化提交时会撞车，
        # 追加 6 位随机 hex 保证即使同一秒提交两次也是两个不同种子（不会同名）。
        # 用户手动填了 seed_text 时仍严格按 seed 派生（同 seed 恒同名，可复现）。
        pseudo_vid = seed_text or (
            f"GEN-{datetime.now().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3)}"
        )
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
        outdir = GEN_DIR / stamp
        outdir.mkdir(parents=True, exist_ok=True)
        _job_update(job_id, run=stamp)
        _job_log(job_id, f"输出目录 {stamp}")

        # 用户指定：全部只用 Al-Farabi 这一张在读证明模板，其它标准材料和其他模板一律不生成。
        # 只替换正文首行的姓名，其余像素/文字/日期/印章原样保留。
        _job_update(job_id, current="派生身份")
        ident = None
        try:
            ident = mk.identity_for(pseudo_vid, school)
        except BaseException:                            # noqa: BLE001
            ident = None
        if not isinstance(ident, dict):
            ident = {}
        # Al-Farabi 等学校不在 university_registry.py 里，identity_for 会 SystemExit。
        # 这种情况用项目自带的姓名/生日池按 pseudo_vid 确定性派生：
        #   seed 留空 -> pseudo_vid 是时间戳 -> 每次名字不同（真正的随机观感）；
        #   seed 填了 -> 同一 seed 恒定同一名字（可复现）。
        # 绝不回退到模板原图姓名 "Li Zhao"。
        if not (str(ident.get("first") or "") + str(ident.get("last") or "")).strip():
            import random as _random
            rng = _random.Random(mk.order_seed(pseudo_vid))
            ident["first"] = rng.choice(mk.FIRST_NAMES)
            ident["last"] = rng.choice(mk.LAST_NAMES)
            ident["birth_date"] = (
                f"{rng.randint(1999, 2005)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            )
            ident["email"] = f"{ident['first']}.{ident['last']}@university.edu".lower()
        # 覆盖规则：
        #   两栏都填  -> 用填的 first/last
        #   只填了名  -> 当作完整姓名（兼容 "LiZhao" 直接写在名里）
        #   都留空    -> 用上面按 pseudo_vid 派生的名字
        fn, ln = (first or "").strip(), (last or "").strip()
        if fn and not ln:
            ident["first"], ident["last"] = fn, ""
        elif fn or ln:
            ident["first"], ident["last"] = fn, ln
        if dob:
            ident["birth_date"] = dob.strip()
        if email:
            ident["email"] = email.strip()
        _job_update(job_id, identity=ident)
        _job_log(job_id, f"指定模板 {REF_TEMPLATE_IMAGE}；姓名 {ident.get('first','')} {ident.get('last','')}；生日 {ident.get('birth_date','')}；邮箱 {ident.get('email','')}")

        _job_update(job_id, current="套用指定模板（只改名字）")
        try:
            results.append(_personalize_image_template(ident, outdir))
        except Exception as exc:                        # noqa: BLE001
            errors.append(f"template {REF_TEMPLATE_IMAGE}: {type(exc).__name__}: {exc}")
            _job_log(job_id, f"指定模板失败: {type(exc).__name__}")
        _job_update(job_id, done=1)

        payload = _files_payload(results)
        manifest = {
            "run": stamp, "school": school, "kind": kind,
            "created": datetime.now().isoformat(timespec="seconds"),
            "identity": ident, "docs": payload, "errors": errors,
            "seed": seed_text, "template_ids": template_ids or [],
        }
        try:
            (outdir / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:                               # noqa: BLE001
            pass

        _job_update(job_id, state="done", ended=time.time(), current="完成",
                    files=payload, errors=errors, identity=ident,
                    meta={**(_job_snapshot(job_id) or {}).get("meta", {}),
                          "school": school, "kind": kind})
        _job_log(job_id, f"完成 {len(payload)} 份")
    except BaseException as exc:                        # noqa: BLE001
        # 必须接 BaseException：SystemExit / KeyboardInterrupt 都不是 Exception 的子类，
        # 用 `except Exception` 会让工作线程静默死掉，后台永远停在"正在生成…"
        # （第一次踩坑：identity_for 抛 SystemExit，任务卡了 685 秒还在 running）。
        errors.append(f"{type(exc).__name__}: {exc}")
        _job_update(job_id, state="error", ended=time.time(),
                    current=f"失败：{type(exc).__name__}", errors=errors,
                    files=_files_payload(results))
        _job_log(job_id, f"整体失败 {type(exc).__name__}: {exc}")


def _doc_preview(p: Path, dpi: int = 110) -> "Path | None":
    """给结果卡片做一张内嵌预览图。

    PDF 用 pymupdf 把第 1 页光栅成 PNG 放在原文件旁边（`<stem>_preview.png`），
    下次直接复用；PNG/JPG 本身就能当预览，原样返回。
    没有 pymupdf 或光栅失败时返回 None，页面就只显示下载链接。
    """
    if not p.exists():
        return None
    suffix = p.suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return p
    if suffix != ".pdf":
        return None
    cached = p.with_name(p.stem + "_preview.png")
    if cached.exists() and cached.stat().st_mtime >= p.stat().st_mtime:
        return cached
    try:
        import pymupdf  # noqa: PLC0415

        doc = pymupdf.open(str(p))
        if doc.page_count < 1:
            return None
        doc[0].get_pixmap(dpi=dpi).save(str(cached))
        doc.close()
        return cached if cached.exists() else None
    except Exception:                                   # noqa: BLE001
        return None


def _ref_template_specs() -> list:
    """用户指定：全部只用这一张 Al-Farabi 在读证明模板，其它模板一律不参与生成。"""
    src = REF_TEMPLATE_DIR / REF_TEMPLATE_IMAGE
    if not src.is_file():
        return []
    return [{
        "id": urlquote(REF_TEMPLATE_IMAGE, safe=""),
        "name": REF_TEMPLATE_IMAGE,
        "kb": round(src.stat().st_size / 1024, 1),
        "is_image": True,
    }]


def _ref_template_path(template_id: str) -> "Path | None":
    """按 id 找回模板文件；拒绝路径穿越，只允许指定的那张 PNG。"""
    if not template_id or "\x00" in template_id:
        return None
    from urllib.parse import unquote
    try:
        name = unquote(template_id)
    except Exception:                                   # noqa: BLE001
        return None
    if name != REF_TEMPLATE_IMAGE:
        return None
    target = (REF_TEMPLATE_DIR / name).resolve()
    root = REF_TEMPLATE_DIR.resolve()
    if target.parent != root or not target.is_file():
        return None
    return target


def _ref_template_preview(p: Path, dpi: int = 90) -> "Path | None":
    """模板库卡片缩略图：PNG 原图直接返回；PDF 走 PyMuPDF 光栅首页。"""
    REF_TEMPLATE_PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        return p
    cached = REF_TEMPLATE_PREVIEW_DIR / (p.stem + ".png")
    if cached.exists() and cached.stat().st_mtime >= p.stat().st_mtime:
        return cached
    try:
        import pymupdf  # noqa: PLC0415

        doc = pymupdf.open(str(p))
        if doc.page_count < 1:
            doc.close()
            return None
        doc[0].get_pixmap(dpi=dpi).save(str(cached))
        doc.close()
        return cached if cached.exists() else None
    except Exception:                                   # noqa: BLE001
        return None


# 每份参考模板里「样例身份」的落点：这些值在生成时替换成当前身份。
# key 用文件名片段匹配，模板改名后只要片段还在就仍能命中。
_REF_TEMPLATE_FIELD_MAP = [
    ("102745098-james-holmes", [("James Holmes", "full_name"), ("James", "first"), ("Holmes", "last")]),
    ("341541111-csuf", [("Adrian Leal", "full_name"), ("889022596", "student_id")]),
    ("379271876-nyu", [("Joshua Bunch", "full_name"), ("06/21", "dob_mmdd"), ("N10833172", "student_id")]),
    ("459222147-tamu", [("Kelsie Aileen Sartor", "full_name"), ("Kelsie A Sartor", "full_name"),
                        ("XXXXX5576", "student_id"), ("16-MAY-2017", "dob_ddmonyyyy"),
                        ("02/21/****", "dob_mmdd_masked")]),
    ("478920054-", [("Noah Henry", "full_name"), ("915923700", "student_id"), ("Noah", "first")]),
    ("659037540-conditional", [("Mohammed Siddeeq Ahmed", "full_name"), ("31410", "student_id"),
                               ("SIDDEEQAHMED1598@GMAIL.COM", "email")]),
    ("724960268-aman-kumar", [("Aman Kumar Modak", "full_name"), ("751006271", "student_id"),
                              ("734060430", "alt_id")]),
    ("774546800-letter-53", [("Abhishek Sharma Kafley", "full_name"), ("751006271", "student_id"),
                             ("734060430", "alt_id")]),
    ("802676661-admit-letter", [("Anupam", "first"), ("002412066", "student_id")]),
    ("818716883-northeastern", [("Frank Warren", "first"), ("Nortey", "last"),
                                ("1976/04/12", "dob_yyyymmdd"), ("002062389", "student_id")]),
    ("877045786-acceptance", [("Rodrick", "first")]),
    ("919828350-rituraj", [("Rituraj", "first"), ("RIT/1261483", "alt_id")]),
]


def _ref_value_for(ident: dict, field: str) -> str:
    """从当前派生身份里取某个字段的替换文本。"""
    ident = ident if isinstance(ident, dict) else {}
    first = str(ident.get("first") or "").strip()
    last = str(ident.get("last") or "").strip()
    sid = str(ident.get("student_id") or "").strip()
    dob_raw = str(ident.get("birth_date") or ident.get("dob") or "").strip()
    parsed = None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%b-%Y"):
        try:
            parsed = datetime.strptime(dob_raw, fmt)
            break
        except ValueError:
            pass
    email = str(ident.get("email") or "").strip().lower()
    if not email and (first or last):
        email = f"{first}.{last}@university.edu".lower()
    values = {
        "full_name": f"{first} {last}".strip(),
        "first": first,
        "last": last,
        "student_id": sid,
        "alt_id": sid,
        "email": email,
        "dob_mmdd": parsed.strftime("%m/%d") if parsed else dob_raw,
        "dob_yyyymmdd": parsed.strftime("%Y/%m/%d") if parsed else dob_raw,
        "dob_ddmonyyyy": parsed.strftime("%d-%b-%Y").upper() if parsed else dob_raw,
        "dob_mmdd_masked": parsed.strftime("%m/%d/****") if parsed else dob_raw,
        "term": str(ident.get("term_label") or "").strip(),
    }
    return values.get(field, "")


def _personalize_reference_template(template_id: str, ident: dict, outdir: Path) -> Path:
    """按选中的参考模板生成一份带当前身份的 PDF。

    做法：找到模板里的样例姓名/学号/生日，用 PyMuPDF 的 redaction 覆盖后写回
    生成值；表单型 PDF（TAMU）走 widget 赋值。没有任何命中时至少打一行身份落款，
    保证「选了模板」这件事在产物里看得见。
    """
    import pymupdf  # noqa: PLC0415

    src = _ref_template_path(template_id)
    if src is None:
        raise RuntimeError(f"无效模板: {template_id}")
    pairs = []
    lower = src.name.lower()
    for key, fields in _REF_TEMPLATE_FIELD_MAP:
        if key in lower:
            pairs = list(fields)
            break

    doc = pymupdf.open(str(src))
    replaced = 0
    try:
        for page in doc:
            for widget in list(page.widgets() or []):
                try:
                    current = str(widget.field_value or "").strip()
                except Exception:                       # noqa: BLE001
                    current = ""
                for sample, field in pairs:
                    if current == sample:
                        try:
                            widget.field_value = _ref_value_for(ident, field)
                            widget.update()
                            replaced += 1
                        except Exception:               # noqa: BLE001
                            pass
                        break
            for sample, field in sorted(pairs, key=lambda x: -len(x[0])):
                value = _ref_value_for(ident, field)
                if not value:
                    continue
                rects = page.search_for(sample)
                if not rects:
                    continue
                # helv 没有中/日/韩字形，遇到非 ASCII 会写成 "?"；改用内置 CJK 字体。
                # 参考模板本身是英文信函，但派生身份可能是中文/日文姓名（kind=jp/in）。
                value_has_cjk = any(ord(ch) > 127 for ch in value)
                text_font = "china-s" if value_has_cjk else "helv"
                width_factor = 1.0 if value_has_cjk else 0.52
                plans = []
                for rect in rects:
                    fs = max(6.0, min(12.0, rect.height * 0.9))
                    need = max(1, len(value)) * fs * width_factor
                    if need > rect.width:
                        fs = max(5.0, fs * rect.width / need)
                    plans.append((rect, fs))
                for rect, fs in plans:
                    try:
                        page.add_redact_annot(rect, text=value, fontsize=fs,
                                               fontname=text_font, text_color=(0, 0, 0),
                                               fill=(1, 1, 1))
                        replaced += 1
                    except Exception:                   # noqa: BLE001
                        pass
                if plans:
                    try:
                        page.apply_redactions()
                    except Exception:                   # noqa: BLE001
                        pass
        if replaced == 0:
            footer = f"Prepared for {_ref_value_for(ident, 'full_name')} | ID {_ref_value_for(ident, 'student_id')}"
            footer_font = "china-s" if any(ord(ch) > 127 for ch in footer) else "helv"
            for page in doc:
                page.insert_text((24, page.rect.height - 18), footer,
                                 fontsize=8, fontname=footer_font,
                                 color=(0.25, 0.25, 0.25))
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", src.stem)[:60]
        out = outdir / f"ref_{stem}.pdf"
        doc.save(str(out), garbage=3, deflate=True)
        return out
    finally:
        doc.close()


def _personalize_image_template(ident: dict, outdir: Path) -> Path:
    """唯一的参考模板：Al-Farabi 在读证明 PNG。

    只替换正文首行的姓名（原图 "Li Zhao"），其余像素原样保留：
    从姓名上方同一 x 区间的空白条带复制等尺寸背景盖住旧名字，再在相同位置
    重新绘制新名字。名字含中文/日文时用系统 CJK 字体，避免问号方块。
    """
    from PIL import Image, ImageDraw, ImageFont

    src = REF_TEMPLATE_DIR / REF_TEMPLATE_IMAGE
    if not src.is_file():
        raise RuntimeError(f"模板不存在: {src}")
    first = str((ident or {}).get("first") or "").strip()
    last = str((ident or {}).get("last") or "").strip()
    full = f"{first} {last}".strip() or "Li Zhao"

    im = Image.open(src).convert("RGB")
    # 精确量到的旧姓名区域（含少量留白），右边 "is a doctoral" 从 x277 开始。
    x0, y0, x1, y1 = 165, 581, 264, 604
    h = y1 - y0
    patch = im.crop((x0, y0 - h, x1, y0))   # 姓名行正上方的干净底纹
    im.paste(patch, (x0, y0))
    draw = ImageDraw.Draw(im)

    has_cjk = any(ord(ch) > 127 for ch in full)
    font_path = (r"C:\Windows\Fonts\msyh.ttc" if has_cjk
                 else r"C:\Windows\Fonts\times.ttf")
    size = 26 if has_cjk else 30
    max_w = 106                             # 不能碰到后面的 "is a doctoral"
    for _ in range(20):
        font = ImageFont.truetype(font_path, size)
        box = draw.textbbox((0, 0), full, font=font)
        w = box[2] - box[0]
        if w <= max_w or size <= 12:
            break
        size -= 1
    draw.text((x0 + 2 - box[0], y0 + 1 - box[1]), full,
              font=font, fill=(52, 49, 46))  # 与原文字色 (76,73,70) 接近
    out = outdir / "Al-Farabi-Certificate.png"
    im.save(out)
    return out


@app.route("/reference-templates")
@login_required
def reference_templates():
    """后台模板库：列出导入的 12 份参考 PDF，带第一页预览和原文下载。"""
    tpls = []
    for spec in _ref_template_specs():
        p = _ref_template_path(spec["id"])
        preview = ""
        if p is not None:
            prev = _ref_template_preview(p)
            if prev is not None:
                try:
                    if prev.parent == REF_TEMPLATE_DIR.resolve() or prev.parent == REF_TEMPLATE_DIR:
                        preview = url_for("reference_template_file", template_id=spec["id"])
                    else:
                        preview = url_for(
                            "reference_template_preview",
                            filename=urlquote(prev.name, safe=""),
                        )
                except Exception:                       # noqa: BLE001
                    preview = ""
        tpls.append({**spec, "preview": preview, "is_image": True,
                     "url": url_for("reference_template_file", template_id=spec["id"])})
    return render_template(
        "reference_templates.html",
        title="参考模板库",
        active="reference-templates",
        templates=tpls,
    )


@app.route("/reference-templates/file/<path:template_id>")
@login_required
def reference_template_file(template_id: str):
    p = _ref_template_path(template_id)
    if p is None:
        abort(404)
    return send_file(
        p, mimetype="image/png" if p.suffix.lower() == ".png" else "application/pdf",
        as_attachment=False, download_name=p.name,
    )


@app.route("/reference-templates/preview/<path:filename>")
@login_required
def reference_template_preview(filename: str):
    from urllib.parse import unquote
    name = unquote(filename)
    if Path(name).name != name or not name.lower().endswith(".png"):
        abort(404)
    p = (REF_TEMPLATE_PREVIEW_DIR / name).resolve()
    if p.parent != REF_TEMPLATE_PREVIEW_DIR.resolve() or not p.is_file():
        abort(404)
    return send_file(p, mimetype="image/png", as_attachment=False)


@app.route("/generator", methods=["GET", "POST"])
@login_required
def generator():
    schools = _generator_schools()
    kind_of = {v: k for v, _l, k in schools}
    # 学校列表已收窄到哈萨克斯坦，国家按钮也只下发实际存在的线路，
    # 避免页面上还挂着 美国/日本/印度 三个 0 所学校的空按钮。
    present_kinds = {k for _v, _l, k in schools}
    visible_kind_short = {k: v for k, v in _KIND_SHORT.items() if k in present_kinds}

    form = {
        "school": request.form.get("school", "") if request.method == "POST" else
                  (schools[0][0] if schools else ""),
        "first": request.form.get("first", ""),
        "last": request.form.get("last", ""),
        "dob": request.form.get("dob", ""),
        "email": request.form.get("email", ""),
        "seed_text": request.form.get("seed_text", ""),
        "docs": request.form.getlist("docs"),
        "template_ids": [v for v in request.form.getlist("template_ids") if v],
    }
    # GET 回显或 POST 无效模板时，只保留后台实际存在的模板 id
    valid_ids = {s["id"] for s in _ref_template_specs()}
    form["template_ids"] = [v for v in form["template_ids"] if v in valid_ids]
    kind = kind_of.get(form["school"], "us")
    doc_choices = _KIND_DOCS.get(kind, US_DOCS)
    if request.method == "POST" and not form["docs"]:
        form["docs"] = [d[0] for d in doc_choices]

    # POST：只登记任务并立刻跳转，真正的渲染在工作线程里跑
    if request.method == "POST":
        csrf_protect()
        total = 1
        job_id = _job_new(kind, total, {"school": form["school"], "kind": kind,
                                        "docs": form["docs"], "email": form["email"],
                                        "template_ids": form["template_ids"]})
        threading.Thread(
            target=_run_generation,
            args=(job_id, kind, form["school"], form["docs"],
                  (form["seed_text"] or "").strip(), form["first"],
                  form["last"], form["dob"], form["template_ids"],
                  form["email"]),
            name=f"gen-{job_id}", daemon=True,
        ).start()
        return redirect(url_for("generator", job=job_id))

    # GET：带 ?job= 时按任务状态渲染（running 显示进度条，done 显示结果）
    job = None
    job_id = (request.args.get("job") or "").strip()
    if job_id:
        job = _job_snapshot(job_id)
        if job:
            form["school"] = job["meta"].get("school", form["school"])
            form["docs"] = job["meta"].get("docs", form["docs"])
            form["email"] = job["meta"].get("email", form["email"])
            form["template_ids"] = [v for v in job["meta"].get("template_ids", [])
                                    if v in valid_ids]
            kind = job["meta"].get("kind", kind)
            doc_choices = _KIND_DOCS.get(kind, US_DOCS)

    files = job["files"] if job else []
    errors = job["errors"] if job else []
    used_identity = job["identity"] if job else None
    gen_dir_name = job["run"] if job else ""

    return render_template(
        "generator.html",
        title="材料生成器",
        active="generator",
        schools=schools,
        kind=kind,
        kind_label=_KIND_LABELS.get(kind, _KIND_LABELS["us"]),
        doc_choices=doc_choices,
        # 换学校时前端要自己换勾选项（不再提交表单），所以各条线的清单都要下发。
        doc_sets={k: [list(d) for d in v] for k, v in _KIND_DOCS.items()},
        kind_by_school=kind_of,
        kind_labels=dict(_KIND_LABELS),
        # 学校列表已收窄到哈萨克斯坦，国家按钮也只下发实际存在的线路，
        # 避免页面上还挂着 美国/日本/印度 三个 0 所学校的空按钮。
        kind_short=visible_kind_short,
        form=form,
        ref_templates=[{**s, "preview": ""} for s in _ref_template_specs()],
        files=files,
        errors=errors,
        identity=used_identity,
        outdir=gen_dir_name,
        job=job,
    )


@app.route("/generator/job/<job_id>")
@login_required
def generator_job(job_id: str):
    """给页面轮询用的进度接口。"""
    job = _job_snapshot(job_id)
    if not job:
        return jsonify({"ok": False, "state": "missing", "message": "任务已过期，请重新生成"})
    started = job.get("started") or job.get("created") or time.time()
    ended = job.get("ended")
    return jsonify({
        "ok": True,
        "id": job["id"],
        "state": job["state"],
        "done": job["done"],
        "total": job["total"],
        "pct": int(min(100, round(100.0 * job["done"] / max(job["total"], 1)))),
        "current": job["current"],
        "elapsed": round((ended or time.time()) - started, 1),
        "run": job["run"],
        "errors": job["errors"],
        "log": job["log"][-6:],
    })


@app.route("/generator/zip/<run_name>")
@login_required
def generator_zip(run_name: str):
    """把一次生成的所有物料打成一个 zip 下载。

    和 /docs/zip 的区别：那边是 data/docs/<verificationId>/（机器人正式下单的
    产物），这边是 admin_web/static/generated/packs/<run>/（生成器直出的）。
    两边目录结构不同，所以各自一个路由，共用同一套 _safe_dir 防穿越。

    ⚠ 打包清单必须以 manifest.json 的 docs 为准，不能直接把目录塞进 zip：
    生成器内部会先渲染整套物料再按勾选过滤，没勾的文件仍然落在磁盘上，
    整目录打包会把用户没要的成绩单/回执一起打包进下载包。
    """
    folder = _safe_dir(GEN_DIR, run_name)
    manifest = folder / "manifest.json"
    label = run_name
    allowed: set[str] | None = None
    if manifest.is_file():
        try:
            meta = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        school = str(meta.get("school") or "").strip()
        if school:
            # zip 名带上学校，下载下来一眼能认出是哪一份
            label = f"{run_name}_{school}"
        docs = meta.get("docs")
        if isinstance(docs, list) and docs:
            allowed = {"manifest.json"}
            for d in docs:
                if not isinstance(d, dict):
                    continue
                name = str(d.get("name") or "").strip()
                if name:
                    allowed.add(name)
                preview = str(d.get("preview") or "").strip()
                if preview:
                    allowed.add(preview.rsplit("/", 1)[-1])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            if allowed is not None and path.name not in allowed:
                continue
            zf.write(path, path.relative_to(folder).as_posix())
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{label}.zip",
    )


if __name__ == "__main__":
    app.run(host=ADMIN_WEB_HOST, port=ADMIN_WEB_PORT, debug=False)
