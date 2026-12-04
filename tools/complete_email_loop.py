"""完成 SheerID 的 emailLoop：用邮件里的 emailToken 确认邮箱。

两条路径都试：
    1. GET 确认链接（页面会自动提交 token）
    2. POST /rest/v2/verification/{id}/step/emailLoop  {"emailToken": "..."}
每步都打印 HTTP 状态与 currentStep，绝不假设成功。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
OUT = BASE / "one-verify-tool" / "test_output" / "sheerid"


def load_env() -> None:
    p = BASE / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def status(v, vid, base):
    data, code = v._sheerid_request("GET", f"{base}/rest/v2/verification/{vid}")
    step = data.get("currentStep") if isinstance(data, dict) else None
    print(f"  -> HTTP {code}  currentStep={step}  errors={data.get('errorIds') if isinstance(data, dict) else '?'}")
    return data, code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", default="6b0d412b2cbe4258e6ad0ea6")
    ap.add_argument("--token", default=None, help="邮件里的 6 位数字 token")
    ap.add_argument("--link", default=None, help="邮件里的完整确认链接")
    args = ap.parse_args()
    load_env()

    from one import config
    from one.sheerid_verifier import SheerIDVerifier

    token = args.token
    if not token and args.link:
        m = re.search(r"emailToken=([A-Za-z0-9]+)", args.link)
        token = m.group(1) if m else None
    if not token:
        # 从最近一封邮件里取
        blob = (OUT / "gmail_latest.json")
        if blob.exists():
            mails = json.loads(blob.read_text(encoding="utf-8"))
            for link in (mails[0].get("links") or []):
                m = re.search(r"emailToken=([A-Za-z0-9]+)", link)
                if m:
                    token, args.link = m.group(1), link
                    break
    if not token:
        print("!! 没拿到 emailToken")
        return 2

    v = SheerIDVerifier(args.vid)
    base = config.SHEERID_BASE_URL
    print(f"vid   = {args.vid}")
    print(f"token = {token}")
    print("\n[0] 提交前状态")
    status(v, args.vid, base)

    if args.link:
        print(f"\n[1] GET 确认链接")
        try:
            r = v.http_client.get(args.link, headers={
                "User-Agent": v.user_agent,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9",
            }, follow_redirects=True)
            print(f"  HTTP {r.status_code}  final={str(r.url)[:120]}  len={len(r.text)}")
        except Exception as exc:  # noqa: BLE001
            print(f"  GET 失败: {type(exc).__name__}: {exc}")
        print("[2] GET 后状态")
        data, _ = status(v, args.vid, base)
        if isinstance(data, dict) and data.get("currentStep") != "emailLoop":
            print("\n✅ emailLoop 已通过")
            return 0

    print(f"\n[3] POST step/emailLoop  emailToken={token}")
    data, code = v._sheerid_request(
        "POST", f"{base}/rest/v2/verification/{args.vid}/step/emailLoop",
        {"emailToken": token})
    print(f"  HTTP {code}")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:1200] if isinstance(data, dict)
          else str(data)[:600])

    print("\n[4] 最终状态")
    data, _ = status(v, args.vid, base)
    step = data.get("currentStep") if isinstance(data, dict) else None
    print(f"\ncurrentStep = {step}")
    if step == "docUpload":
        print("→ 下一步：上传在读证明")
    return 0


if __name__ == "__main__":
    sys.exit(main())
