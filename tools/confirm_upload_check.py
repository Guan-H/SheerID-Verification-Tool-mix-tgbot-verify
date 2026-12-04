"""一条链路：邮件取确认链接 → 浏览器打开确认 → 上传已提交文件 → 轮询校验结果。

用法：
    # 1) 全部自动：用邮箱里最新一封 SheerID 邮件的链接
    python tools/confirm_upload_check.py

    # 2) 指定验证单（会去邮箱里找它的确认链接）
    python tools/confirm_upload_check.py --vid 6b1239442c9ce137faffa63f

    # 3) 直接给链接 + 指定文件
    python tools/confirm_upload_check.py --link "https://services.sheerid.com/verify/.../...?verificationId=...&emailToken=..." --doc "data/manual_submits/<vid>/<stamp>/x.png"

    # 4) 只看状态，不打开链接、不上传
    python tools/confirm_upload_check.py --vid <vid> --status-only
"""
import argparse
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
API = "https://services.sheerid.com/rest/v2"


def load_env() -> None:
    p = BASE / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _client():
    """优先走 SHEERID_PROXY，失败回落直连。"""
    import httpx
    proxy = (os.environ.get("SHEERID_PROXY") or "").strip()
    if proxy:
        return httpx.Client(proxy=proxy, timeout=30.0, trust_env=False,
                            headers={"User-Agent": UA, "Accept": "application/json"})
    return httpx.Client(timeout=30.0, trust_env=False,
                        headers={"User-Agent": UA, "Accept": "application/json"})


def get_status(vid: str) -> dict:
    """先走代理，失败再直连（代理抖动时别把结论判成"链接失效"）。"""
    import httpx
    proxy = (os.environ.get("SHEERID_PROXY") or "").strip() or None
    attempts = [proxy, None] if proxy else [None]
    last = ""
    for px in attempts:
        try:
            with httpx.Client(proxy=px, timeout=25.0, trust_env=False,
                              headers={"User-Agent": UA,
                                       "Accept": "application/json"}) as c:
                r = c.get(f"{API}/verification/{vid}")
                return {"http": r.status_code, "data": r.json(), "via": "proxy" if px else "direct"}
        except Exception as exc:  # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
    return {"http": 0, "data": {"error": last}, "via": "none"}


def newest_manual_file(vid: str) -> Path | None:
    root = BASE / "data" / "manual_submits" / vid
    if not root.is_dir():
        return None
    files = [p for p in root.rglob("*") if p.is_file()]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


VID_RE = re.compile(r"[?&]verificationId=([A-Za-z0-9_-]{8,64})")


def parse_vid_from_link(link: str) -> str | None:
    """从链接里**精确**取 verificationId（必须带参数名，不做子串匹配）。"""
    if not link:
        return None
    m = VID_RE.search(link)
    return m.group(1) if m else None


def find_email_link(vid: str | None = None) -> tuple[str | None, dict | None]:
    """在邮箱里找 SheerID 确认链接。

    vid 非空时，**必须**链接里的 verificationId 与之逐字符相等才算命中；
    只做子串包含判断会把 6b10d303… 和 6b10d303x… 这种混在一起。
    """
    from tools.read_gmail_socks import fetch
    mails = fetch(limit=15)
    for m in mails:
        for link in m.get("links") or []:
            if "services.sheerid.com/verify" not in link:
                continue
            link_vid = parse_vid_from_link(link)
            if not link_vid:
                continue
            if vid and link_vid.lower() != vid.strip().lower():
                continue
            if "emailToken=" in link or not vid:
                return link, m
    return None, None


def open_confirm(link: str) -> dict:
    from onestudent.browser_flow import open_confirm_link
    return asyncio.run(open_confirm_link(link, wait_seconds=15.0))


def upload(vid: str, doc: Path) -> dict:
    from one.sheerid_verifier import SheerIDVerifier
    v = SheerIDVerifier(vid)
    data = doc.read_bytes()
    ext = doc.suffix.lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "pdf": "application/pdf"}.get(ext.lstrip("."), "application/octet-stream")
    upload_name = doc.name
    print(f"  file={doc.name}  {len(data)/1024:.1f} KB  mime={mime}")
    body = {"files": [{"fileName": upload_name, "mimeType": mime,
                       "fileSize": len(data)}]}
    resp, code = v._sheerid_request(
        "POST", f"{API}/verification/{vid}/step/docUpload", body)
    print(f"  [1/3] POST docUpload -> HTTP {code}")
    docs = (resp or {}).get("documents") or [] if isinstance(resp, dict) else []
    if not docs:
        return {"ok": False, "step": "docUpload", "http": code, "resp": resp}
    upload_url = docs[0].get("uploadUrl") or ""
    ok = v._upload_to_s3(upload_url, data)
    print(f"  [2/3] PUT S3 -> {'OK' if ok else 'FAIL'}")
    if not ok:
        return {"ok": False, "step": "s3"}
    resp2, code2 = v._sheerid_request(
        "POST", f"{API}/verification/{vid}/step/completeDocUpload")
    print(f"  [3/3] POST completeDocUpload -> HTTP {code2}")
    return {"ok": 200 <= code2 < 300, "step": "complete", "http": code2, "resp": resp2}


def verdict(st: dict) -> str:
    d = st.get("data") or {}
    step = d.get("currentStep")
    errors = d.get("errorIds") or []
    if step == "complete" or d.get("currentState") in ("COMPLETE", "APPROVED"):
        return "通过 ✅"
    if step == "error" or errors:
        return f"不通过 ❌ currentStep={step} errorIds={errors} detail={d.get('errorDetailId')}"
    return f"处理中/待处理 currentStep={step}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--link", default=None)
    ap.add_argument("--vid", default=None,
                    help="期望的 verificationId；给了就强制核对链接里的值必须与之相等")
    ap.add_argument("--doc", default=None)
    ap.add_argument("--status-only", action="store_true")
    ap.add_argument("--link-only", action="store_true",
                    help="只从邮件取链接并核对 verificationId，不查状态、不开浏览器、不上传")
    ap.add_argument("--poll", type=int, default=6)
    ap.add_argument("--interval", type=float, default=10.0)
    args = ap.parse_args()
    load_env()

    expected_vid = (args.vid or "").strip() or None
    vid = expected_vid
    link = args.link

    # ---------- 1) 取链接（--link 或 邮箱） ----------
    mail = None
    if link:
        link_vid = parse_vid_from_link(link)
        print("== 链接核对 ==")
        print(f"  期望 verificationId : {expected_vid or '（未指定，按链接取值）'}")
        print(f"  链接 verificationId : {link_vid or '（解析失败）'}")
        if not link_vid:
            print("  ✗ 链接里没有 verificationId 参数，拒绝使用")
            return 4
        if expected_vid and link_vid.lower() != expected_vid.lower():
            print(f"  ✗ 不一致：链接属于 {link_vid}，不是 {expected_vid}，拒绝使用")
            return 4
        print("  ✓ 一致")
        vid = link_vid
    else:
        print("== 从邮箱取确认链接 ==")
        if expected_vid:
            print(f"  期望 verificationId : {expected_vid}")
        link, mail = find_email_link(expected_vid)
        if not link:
            if expected_vid:
                print(f"  ✗ 邮箱里没有 verificationId={expected_vid} 的确认链接")
                print("     （确认信可能发到了别的邮箱，或这单还没触发 emailLoop）")
            else:
                print("  ✗ 邮箱里没有可用的 SheerID 确认链接")
            return 4
        link_vid = parse_vid_from_link(link)
        print(f"  邮件时间            : {mail.get('date')}")
        print(f"  邮件主题            : {mail.get('subject')}")
        print(f"  链接 verificationId : {link_vid}")
        if expected_vid and (link_vid or "").lower() != expected_vid.lower():
            print(f"  ✗ 不一致：链接属于 {link_vid}，不是 {expected_vid}，拒绝使用")
            return 4
        print("  ✓ 与期望一致" if expected_vid else "  ✓ 已解析")
        vid = link_vid

    print(f"\n  链接: {link[:120]}...")

    if args.link_only:
        print("\n（--link-only：只核对链接，不查状态/不开浏览器/不上传）")
        return 0

    print(f"\n== 当前状态 {vid} ==")
    st = get_status(vid)
    print(f"  HTTP {st['http']}  {json.dumps(st['data'], ensure_ascii=False)[:400]}")
    if st.get("http") != 200:
        print("\n结论：该验证单不存在或链接已失效。")
        return 2
    d = st["data"]
    if d.get("currentStep") == "error":
        print(f"\n结论：{verdict(st)} —— 终态，无法再上传。")
        return 3
    if args.status_only:
        print(f"\n结论：{verdict(st)}")
        return 0

    if link:
        print("\n== 用浏览器打开确认链接（推进 emailLoop） ==")
        res = open_confirm(link)
        print(f"  ok={res.get('ok')}  final_url={res.get('final_url', '')[:120]}")
        if not res.get("ok"):
            print(f"  error: {res.get('error')}")
        time.sleep(3)

    print("\n== 等待进入 docUpload ==")
    for i in range(6):
        st = get_status(vid)
        step = (st.get("data") or {}).get("currentStep")
        print(f"  [{i}] currentStep={step}")
        if step == "docUpload":
            break
        if step == "error":
            print(f"\n结论：{verdict(st)}")
            return 3
        time.sleep(5)

    doc = Path(args.doc) if args.doc else newest_manual_file(vid)
    if not doc or not doc.exists():
        print(f"\n未找到要上传的文件（data/manual_submits/{vid}/ 为空）")
        return 2
    print(f"\n== 上传文件 {doc} ==")
    up = upload(vid, doc)
    print(f"  result: {json.dumps(up, ensure_ascii=False)[:500]}")
    if not up.get("ok"):
        return 1

    print(f"\n== 轮询结果 ({args.poll} × {args.interval}s) ==")
    for i in range(args.poll):
        st = get_status(vid)
        d = st.get("data") or {}
        print(f"  [{i}] currentStep={d.get('currentStep')} errorIds={d.get('errorIds')}"
              f" state={d.get('currentState')}")
        if d.get("currentStep") in ("complete", "error"):
            break
        time.sleep(args.interval)
    print(f"\n最终结论：{verdict(st)}")
    out = BASE / "one-verify-tool" / "test_output" / "sheerid"
    out.mkdir(parents=True, exist_ok=True)
    (out / "confirm_upload_result.json").write_text(
        json.dumps({"vid": vid, "link": link, "upload": up, "final": st},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已存 {out / 'confirm_upload_result.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
