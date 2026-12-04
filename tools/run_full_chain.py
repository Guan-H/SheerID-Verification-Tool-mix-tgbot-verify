"""一键跑完 SheerID 提交链：浏览器填表 -> 邮箱确认 -> 提交文档 -> 轮询终态。

每一步都检查前一步的输出标记，失败即停，绝不空跑后面的步骤（每个账号只有
两次驳回额度，浪费一次就是整单作废）。

用法：
    python tools/run_full_chain.py --vid <ID> --first Shangtian --last Fei \
        --email you@example.com --doc one-verify-tool/test_output/sheerid/class_schedule.jpg
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / "venv" / "Scripts" / "python.exe")
if not Path(PY).exists():
    PY = sys.executable


def run(args: list[str], label: str, timeout: int = 300) -> tuple[int, str]:
    print(f"\n{'=' * 70}\n[{label}] {' '.join(args[1:])}\n{'=' * 70}", flush=True)
    t0 = time.time()
    p = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    print(out, flush=True)
    print(f"[{label}] exit={p.returncode} elapsed={time.time() - t0:.1f}s", flush=True)
    return p.returncode, out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", required=True)
    ap.add_argument("--first", required=True)
    ap.add_argument("--last", required=True)
    ap.add_argument("--email", required=True)
    ap.add_argument("--birth", default="2004-03-15")
    ap.add_argument("--doc", required=True)
    ap.add_argument("--school", default="Pennsylvania State University-Main Campus")
    a = ap.parse_args()

    vid = a.vid
    doc = Path(a.doc)
    if not doc.exists():
        print(f"doc not found: {doc}")
        return 2

    # ---- 1. 浏览器填表（过 captcha） ----
    # submit_sheerid_browser.py 收的是完整 verify URL，不是裸 ID；
    # 机构名由该脚本内部固定为 PSU-Main Campus（org id 2565）。
    verify_url = (f"https://services.sheerid.com/verify/67c8c14f5f17a83b745e3f82/"
                  f"?verificationId={vid}")
    rc, out = run([PY, "tools/submit_sheerid_browser.py", "--url", verify_url,
                   "--first", a.first, "--last", a.last, "--email", a.email,
                   "--birth", a.birth], "step1-browser", 300)
    if "emailLoop" not in out:
        print("\n!! 浏览器填表未把状态推到 emailLoop，停止（不消耗审核额度）")
        return 1
    print("\n[ok] 状态 = emailLoop")

    # ---- 2. 读邮箱拿 emailToken ----
    rc, out = run([PY, "tools/read_gmail.py", "--wait", "300", "--limit", "5"], "step2-gmail", 340)
    # 必须锚定本单的 verificationId，且 token 只取纯数字——旧实现用
    # "".join(c for c in tail if c.isalnum()) 会把后面的 https... 一起吞进来，
    # 变成 "185877httpss" 这种脏 token，POST 直接 400。
    import re as _re
    hit = _re.search(rf"verificationId={vid}&(?:amp;)?emailToken=(\d{{4,10}})", out)
    if not hit:
        print("\n!! 邮箱里没找到本单（%s）带 emailToken 的链接，停止" % vid)
        return 1
    m = hit.group(1)
    print(f"\n[ok] emailToken = {m}")

    # ---- 3. POST emailLoop 推进到 docUpload ----
    rc, out = run([PY, "tools/complete_email_loop.py", "--vid", vid,
                   "--token", m], "step3-email-loop", 120)
    if "docUpload" not in out:
        print("\n!! emailLoop 未推进到 docUpload，停止")
        return 1
    print("\n[ok] 状态 = docUpload")

    # ---- 4. 上传文档 ----
    rc, out = run([PY, "tools/upload_doc.py", "--vid", vid,
                   "--doc", str(doc), "--poll", "20"], "step4-upload", 600)
    print("\n[final] 见上方轮询输出")
    return 0 if "docReviewLimitExceeded" not in out else 3


if __name__ == "__main__":
    raise SystemExit(main())
