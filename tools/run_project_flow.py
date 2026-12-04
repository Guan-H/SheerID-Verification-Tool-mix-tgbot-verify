"""跑项目自己的自动化流程（onestudent.GeminiStudentVerifier.verify()），不再手搓。

项目里本来就有完整流水线：
  verify()  → 自动生成姓名/生日（generate_name / generate_birth_date）
            → 按 SHEERID_REGION 选学校池（SHEERID_SCHOOL 可覆盖）
            → Camoufox 填表（Turnstile 由页面自己过）
            → 等邮件；SHEERID_MANUAL_CONFIRM=1 时停在 emailLoop，
              并把全部文档写进 data/docs/<vid>/，返回 manual_confirm_pending
  finish_after_manual_confirm() → 人工点完确认链接后再上传文档并轮询

本脚本只做三件事：灌环境变量、调 verify()、把结果打印出来。
用法：
    python tools/run_project_flow.py --url "<verify 链接>" [--region US] [--school "…"]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_env() -> None:
    p = ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--region", default="US", help="学校池地区（US/JP）")
    ap.add_argument("--country", default="United States",
                    help="浏览器里选的国家；.env 里是「日本」，必须覆盖，"
                         "否则院校下拉框只给日本学校，US 大学永远匹配不上")
    ap.add_argument("--school", default="Illinois Institute of Technology")
    ap.add_argument("--email", default=None)
    ap.add_argument("--first", default="")
    ap.add_argument("--last", default="")
    ap.add_argument("--birth", default="")
    ap.add_argument("--pack", default="iit",
                    choices=["iit", "psu", "jp", "off"],
                    help="生成哪套物料：按单号派生身份后渲染（iit/psu 走美国三件套，"
                         "jp 走 onestudent/jp_documents.py 的在学証明書+領収書）；"
                         "off = 用项目自带生成器")
    ap.add_argument("--manual", action="store_true",
                    help="关掉「同一浏览器会话里自动打开确认链接」，改成停下来等人点。"
                         "默认关闭——项目原本的路径（Bot /verify6）就是同会话自动确认，"
                         "这条路才是被验证过能走到 docUpload 的。")
    a = ap.parse_args()

    load_env()
    # 这些必须由本次调用决定，不能被 .env 里的日本配置污染
    os.environ["SHEERID_REGION"] = a.region
    # 默认 0 = 原始路径：Camoufox 在同一会话里等邮件并 page.goto(确认链接)。
    # 只有显式 --manual 才降级为「人点完再上传」。
    os.environ["SHEERID_MANUAL_CONFIRM"] = "1" if a.manual else "0"
    os.environ["SHEERID_BROWSER_SUBMIT"] = "1"
    os.environ["SHEERID_SCHOOL"] = a.school
    os.environ["SHEERID_COUNTRY"] = a.country
    if a.email:
        os.environ["SHEERID_EMAIL"] = a.email
        os.environ["GMAIL_USER"] = a.email
    if a.first:
        os.environ["SHEERID_FIRST_NAME"] = a.first
    if a.last:
        os.environ["SHEERID_LAST_NAME"] = a.last
    if a.birth:
        os.environ["SHEERID_BIRTH_DATE"] = a.birth
    # 代理：.env 里写的那个如果是死的（历史上 3067 曾经没监听），浏览器会直接崩；
    # 所以先测 TCP 连通性再决定用不用——但绝不能像以前那样看到 "3067" 就无脑丢掉，
    # 现在 3067 是 Karing 的美国出口，丢掉它反而会走 Clash 那条被 Turnstile 拒的 IP。
    _px = os.environ.get("SHEERID_PROXY", "").strip()
    if _px:
        import re as _re
        import socket as _socket
        _m = _re.search(r"@?([\w.\-]+):(\d+)", _px)
        if _m:
            _h, _p = _m.group(1), int(_m.group(2))
            try:
                with _socket.create_connection((_h, _p), timeout=4):
                    print(f"[proxy] {_px} 可达，本次使用")
            except OSError as _e:
                print(f"!! {_px} 连不上（{_e}），本次不用代理")
                os.environ.pop("SHEERID_PROXY", None)

    from onestudent.sheerid_verifier import GeminiStudentVerifier

    vid = GeminiStudentVerifier.parse_verification_id(a.url)

    # --pack：把项目自带的 _generate_and_save 换成「按单号派生身份 + 本校物料」，
    # 其余步骤（Camoufox 填表、同会话开确认链接、docUpload/S3/complete）一律走原逻辑。
    if a.pack != "off":
        import make_pack_for_order as mk  # 同目录，tools/ 已在 sys.path

        # --pack jp（或 日文校名）走 onestudent/jp_documents.py 的在学証明書 + 領収書；
        # --pack iit/psu… 走美国三件套。两条路都必须在进 asyncio 前渲染好。
        is_jp = a.pack in ("jp", "japan") or mk.is_jp_school(a.pack) \
            or mk.is_jp_school(os.environ.get("SHEERID_SCHOOL", ""))
        # --pack india/in（或印度池里的英文校名）走 onestudent/in_documents.py
        is_in = (not is_jp) and (
            a.pack in ("in", "india") or mk.is_in_school(a.pack)
            or mk.is_in_school(os.environ.get("SHEERID_SCHOOL", "")))
        if is_in:
            school_name = (os.environ.get("SHEERID_SCHOOL", "").strip()
                           or (a.pack if mk.is_in_school(a.pack) else ""))
            if not school_name:
                raise SystemExit("印度线需要 SHEERID_SCHOOL（如 Indian Institute of Technology Bombay）或 --pack <英文校名>")
            ident, _made = await asyncio.to_thread(mk.render_pack_in, vid, school_name)
            print(f"[pack] 印度线 {school_name} → {len(_made)} 份: "
                  + ", ".join(f"{p.name}({p.stat().st_size/1024:.0f}KB)" for p in _made))
        elif is_jp:
            school_name = (os.environ.get("SHEERID_SCHOOL", "").strip()
                           or (a.pack if mk.is_jp_school(a.pack) else ""))
            if not school_name:
                raise SystemExit("日本线需要 SHEERID_SCHOOL（如 立命館大学）或 --pack <日文校名>")
            ident, _made = await asyncio.to_thread(mk.render_pack_jp, vid, school_name)
            print(f"[pack] 日本线 {school_name} → {len(_made)} 份: "
                  + ", ".join(f"{p.name}({p.stat().st_size/1024:.0f}KB)" for p in _made))
        else:
            ident = mk.load_or_create(vid, a.pack)
            _made = await asyncio.to_thread(mk.render_pack, ident, receipt=True)
            print(f"[pack] 预渲染 {len(_made)} 份 → data/docs/{vid}/")

        os.environ["SHEERID_FIRST_NAME"] = ident["first"]
        os.environ["SHEERID_LAST_NAME"] = ident["last"]
        os.environ["SHEERID_BIRTH_DATE"] = ident["birth_date"]

        def _packed(self, student_info, _ident=ident, _vid=vid):
            # 只读盘、不渲染：物料必须在进 asyncio 之前用同步上下文渲染好。
            # 在协程里调 one.img_generator 会撞上
            # "It looks like you are using Playwright Sync API inside the asyncio loop"。
            from pathlib import Path as _P
            d = _P("data") / "docs" / _vid
            docs = []
            for p in sorted(d.iterdir()):
                mime = {"png": "image/png", "pdf": "application/pdf"}.get(
                    p.suffix.lstrip(".").lower())
                if not mime:
                    continue
                docs.append((p.read_bytes(), p.name, mime))
            # 让日志/返回值与文档口径一致
            student_info.student_id = _ident["student_id"]
            student_info.email = _ident["email"]
            print(f"[pack] {len(docs)} 份物料: "
                  + ", ".join(f"{n}({len(b)/1024:.0f}KB,{m})" for b, n, m in docs))
            return docs, f"data/docs/{_vid}"

        GeminiStudentVerifier._generate_and_save = _packed
        print("pack           :", a.pack, "->", ident["student_id"], ident["email"])

    print("=" * 70)
    print("verificationId :", vid)
    print("region         :", os.environ["SHEERID_REGION"])
    print("school         :", os.environ["SHEERID_SCHOOL"])
    print("email          :", os.environ.get("SHEERID_EMAIL"))
    print("manual confirm :", os.environ["SHEERID_MANUAL_CONFIRM"])
    print("=" * 70)

    verifier = GeminiStudentVerifier(vid)
    result = await verifier.verify()

    print("\n---- verify() 返回 ----")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str)[:2600])

    if result.get("manual_confirm_pending"):
        print("\n>>> 停在 emailLoop。文档已生成在:", result.get("doc_dir"))
        print(">>> 现在去邮箱点确认链接；点完运行:")
        print(f"    python -c \"import asyncio;from onestudent.sheerid_verifier import "
              f"GeminiStudentVerifier as G;print(asyncio.run(G('{vid}').finish_after_manual_confirm()))\"")
    return 0 if result.get("success") or result.get("manual_confirm_pending") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
