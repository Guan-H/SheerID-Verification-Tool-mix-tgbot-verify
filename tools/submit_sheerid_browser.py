"""用真实浏览器（Camoufox）提交 SheerID 学生信息，绕过 captchaToken 校验。

背景：纯 API 的 POST /step/collectStudentPersonalInfo 会被
`errorIds:['invalidCaptchaToken']` 拒绝 —— SheerID 要求表单由页面自己
完成人机校验后再提交。本脚本直接复用 onestudent/browser_flow.py 里
已经写好的页面操作序列（国家 → 学校 → 生日 → 姓名/邮箱 → 点提交）。

用法：
    python tools/submit_sheerid_browser.py --first Shangtian --last Fei \
        --email you@example.com --birth 2000-01-01

提交后：
    1. 打印浏览器抓到的 POST 响应（status/data）
    2. 用 API 复查 currentStep
    3. 若进入 emailLoop，提示用 tools/read_gmail.py 取确认链接
"""
import argparse
import asyncio
import json
import os
import sys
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


def dump(name: str, payload) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                 encoding="utf-8")
    return p


async def run(args) -> int:
    from onestudent.browser_flow import submit_student_info
    from one import config
    from one.sheerid_verifier import SheerIDVerifier

    vid = SheerIDVerifier.parse_verification_id(args.url)
    if not vid:
        print("!! 无法解析 verificationId")
        return 2

    # 这单申报的是美国大学，国家必须选 United States；
    # .env 里 SHEERID_COUNTRY=日本 是给 OneStudent 用的，这里必须覆盖。
    os.environ["SHEERID_COUNTRY"] = "United States"
    os.environ["SHEERID_BROWSER_HEADLESS"] = "0" if args.headed else "1"

    # 申报院校：必须和要上传的回执上的机构一字不差才是同一个组织。
    # 默认走 IIT——上传的 TouchNet 回执本身就是 IIT 的导出件。
    aliases = [a.strip() for a in args.alias.split(",") if a.strip()] or [
        "Illinois Tech", "Illinois Institute of Technology",
        "IIT", "Illinois Institute of Technology - Main Campus"]

    print("=" * 72)
    print(f"verificationId : {vid}")
    print(f"program        : {args.program or config.PROGRAM_ID}")
    print(f"student        : {args.first} {args.last}  {args.birth}")
    print(f"email          : {args.email}")
    print(f"organization   : {args.school}")
    print(f"aliases        : {aliases}")
    print(f"country        : United States (覆盖 .env)")
    print(f"headless       : {os.environ['SHEERID_BROWSER_HEADLESS']}")
    print("=" * 72)

    result = await submit_student_info(
        verification_id=vid,
        program_id=args.program or config.PROGRAM_ID,
        first_name=args.first,
        last_name=args.last,
        birth_date=args.birth,
        email=args.email,
        organization_name=args.school,
        organization_aliases=aliases,
        headless=(not args.headed),
        timeout=args.timeout,
    )

    print("\n---- browser submit ----")
    print(json.dumps({k: v for k, v in result.items() if k != "diagnostics"},
                     ensure_ascii=False, indent=2, default=str)[:2000])
    diag = result.get("diagnostics") or {}
    print(f"\ndiagnostics.form      : {diag.get('form')}")
    print(f"diagnostics.clicks    : {diag.get('clicks')}")
    print(f"diagnostics.hits      : {diag.get('hits')}")
    print(f"diagnostics.page_text : {str(diag.get('page_text'))[-400:]}")
    dump("browser_submit.json", result)

    print("\n---- API 复查 ----")
    v = SheerIDVerifier(vid)
    data, status = v._sheerid_request(
        "GET", f"{config.SHEERID_BASE_URL}/rest/v2/verification/{vid}")
    print(f"HTTP {status}")
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str)[:1500])
    dump("status_after_browser.json", {"http": status, "data": data})
    step = data.get("currentStep") if isinstance(data, dict) else None
    print(f"\ncurrentStep = {step}")
    if step == "emailLoop":
        print("→ 下一步：收邮件拿确认链接（tools/read_gmail.py）")
    elif step in ("docUpload", "collectDocUpload"):
        print("→ 下一步：上传在读证明（tools/submit_sheerid.py --resume-doc）")
    return 0 if result.get("ok") else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://services.sheerid.com/verify/"
                                      "67c8c14f5f17a83b745e3f82/?verificationId="
                                      "6b0d412b2cbe4258e6ad0ea6")
    ap.add_argument("--program", default=None)
    ap.add_argument("--first", required=True)
    ap.add_argument("--last", required=True)
    ap.add_argument("--email", required=True)
    ap.add_argument("--birth", default="2004-03-15")
    ap.add_argument("--school", default="Illinois Institute of Technology",
                    help="申报院校全名（必须与要上传回执上的机构一致）")
    ap.add_argument("--alias", default="",
                    help="逗号分隔的候选名，用于在下拉框里匹配")
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口")
    ap.add_argument("--timeout", type=float, default=180.0)
    args = ap.parse_args()
    load_env()
    return asyncio.run(run(args))


if __name__ == "__main__":
    sys.exit(main())
