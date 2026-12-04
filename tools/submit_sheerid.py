"""提交 SheerID 学生验证（Google One 学生优惠）。

用法：
    python tools/submit_sheerid.py "<sheerid url>" --first San --last Zhang --email you@example.com

流程与生产代码完全一致（one.sheerid_verifier.SheerIDVerifier）：
    1. 解析 verificationId
    2. 生成 Penn State 在读证明 PNG（机构/邮箱/学号与申报机构同源）
    3. POST collectStudentPersonalInfo
    4. DELETE step/sso（跳过 SSO）
    5. POST docUpload → PUT 到 S3 → POST completeDocUpload
    6. poll_status() 轮询真实状态

任何一步的响应原文都会落盘到 one-verify-tool/test_output/sheerid/，便于复盘。
所有产物、请求体、响应都打印出来；不做任何“假装成功”的兜底。
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

OUT = BASE / "one-verify-tool" / "test_output" / "sheerid"


def load_env() -> None:
    """把 .env 灌进 os.environ（不依赖 python-dotenv）。"""
    path = BASE / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def dump(name: str, payload) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    if isinstance(payload, (dict, list)):
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    elif isinstance(payload, bytes):
        path.write_bytes(payload)
    else:
        path.write_text(str(payload), encoding="utf-8")
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url", help="SheerID 验证链接或裸 verificationId")
    ap.add_argument("--first", required=True)
    ap.add_argument("--last", required=True)
    ap.add_argument("--email", required=True)
    ap.add_argument("--birth", default=None)
    ap.add_argument("--school", default=None, help="organization id，默认 config.DEFAULT_SCHOOL_ID")
    ap.add_argument("--poll", type=int, default=6, help="轮询次数（每次间隔 10s）")
    ap.add_argument("--dry-run", action="store_true", help="只生成文档与请求体，不提交")
    args = ap.parse_args()

    load_env()

    from one.sheerid_verifier import SheerIDVerifier
    from one import config

    vid = SheerIDVerifier.parse_verification_id(args.url)
    if not vid:
        print("!! 无法解析 verificationId")
        return 2

    school_id = args.school or config.DEFAULT_SCHOOL_ID
    school = config.SCHOOLS[school_id]
    print("=" * 72)
    print(f"verificationId : {vid}")
    print(f"program        : {config.PROGRAM_ID}")
    print(f"organization   : {school_id} / idExtended={school['idExtended']} / {school['name']}")
    print(f"student        : {args.first} {args.last}")
    print(f"email          : {args.email}")
    print(f"country/IP     : {os.getenv('SHEERID_COUNTRY', '?')} / proxy={os.getenv('SHEERID_PROXY', '') or '(none)'}")
    print("=" * 72)

    verifier = SheerIDVerifier(vid)
    verifier.user_agent  # noqa: B018  展示随机 UA
    print(f"UA             : {verifier.user_agent}")
    print(f"fingerprint    : {verifier.device_fingerprint}")

    if args.dry_run:
        from one.img_generator import generate_image, DocumentType
        png = generate_image(args.first, args.last, school_id,
                             doc_type=DocumentType.ENROLLMENT_VERIFICATION,
                             university_key="psu")
        path = dump("dryrun_enrollment_verification.png", png)
        print(f"document       : {path} ({len(png)/1024:.1f} KB)")
        return 0

    started = datetime.now()
    result = verifier.verify(
        first_name=args.first,
        last_name=args.last,
        email=args.email,
        birth_date=args.birth,
        school_id=school_id,
    )
    dump("submit_result.json", result)
    print("\n---- submit ----")
    print(json.dumps(result, ensure_ascii=False, indent=2)[:2500])

    if not result.get("success"):
        return 1

    print(f"\n---- poll ({args.poll} × 10s) ----")
    polled = verifier.poll_status(attempts=args.poll, interval=10.0)
    dump("poll_result.json", polled)
    print(json.dumps(polled, ensure_ascii=False, indent=2)[:2500])
    print(f"\nelapsed: {(datetime.now() - started).total_seconds():.1f}s")
    print(f"artifacts: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
