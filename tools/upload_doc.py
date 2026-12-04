"""上传在读证明并完成 SheerID 文档提交。

只做 docUpload 三步（POST docUpload → PUT S3 → POST completeDocUpload），
用于 emailLoop 已经通过的验证单。上传后轮询状态。

用法：
    python tools/upload_doc.py                       # 用 dry-run 生成的 PNG
    python tools/upload_doc.py --doc path\to.png      # 指定文件
    python tools/upload_doc.py --regenerate --first Shangtian --last Fei
"""
import argparse
import json
import os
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", default="6b0d412b2cbe4258e6ad0ea6")
    ap.add_argument("--doc", default=None)
    ap.add_argument("--regenerate", action="store_true")
    ap.add_argument("--first", default="Shangtian")
    ap.add_argument("--last", default="Fei")
    ap.add_argument("--school", default=None)
    ap.add_argument("--poll", type=int, default=6)
    args = ap.parse_args()
    load_env()

    from one import config
    from one.sheerid_verifier import SheerIDVerifier
    from one.img_generator import generate_image, DocumentType

    doc_type = DocumentType.ENROLLMENT_VERIFICATION
    if args.regenerate:
        school_id = args.school or config.DEFAULT_SCHOOL_ID
        png = generate_image(args.first, args.last, school_id, doc_type=doc_type,
                             university_key="psu")
        OUT.mkdir(parents=True, exist_ok=True)
        doc_path = OUT / "upload_enrollment_verification.png"
        doc_path.write_bytes(png)
    else:
        doc_path = Path(args.doc) if args.doc else (OUT / "dryrun_enrollment_verification.png")

    if not doc_path.exists():
        print(f"!! 文档不存在: {doc_path}")
        return 2
    img_data = doc_path.read_bytes()
    # 文件名必须反映**实际内容**：之前固定用 DOC_TYPE 命名，导致把课表
    # 以 enrollment_verification.jpg 的名字提交，属于自相矛盾（声明与内容不符）。
    ext = doc_path.suffix.lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "pdf": "application/pdf"}.get(ext.lstrip("."), "application/octet-stream")
    stem = doc_path.stem
    for prefix in ("src_", "dryrun_", "upload_"):
        if stem.startswith(prefix):
            stem = stem[len(prefix):]
    if stem.endswith("_src"):
        stem = stem[:-4]
    upload_name = f"{stem}{'.jpg' if mime == 'image/jpeg' else ext}"
    print(f"doc      : {doc_path}  ({len(img_data)/1024:.1f} KB)")
    print(f"filename : {upload_name}   mime={mime}")

    v = SheerIDVerifier(args.vid)
    base = config.SHEERID_BASE_URL

    data, code = v._sheerid_request("GET", f"{base}/rest/v2/verification/{args.vid}")
    print(f"currentStep(before) = {data.get('currentStep') if isinstance(data, dict) else '?'}")

    print("\n[1/3] POST step/docUpload")
    body = {"files": [{"fileName": upload_name, "mimeType": mime,
                       "fileSize": len(img_data)}]}
    data, code = v._sheerid_request(
        "POST", f"{base}/rest/v2/verification/{args.vid}/step/docUpload", body)
    print(f"  HTTP {code}")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:1200] if isinstance(data, dict)
          else str(data)[:500])
    docs = (data or {}).get("documents") or []
    if not docs:
        print("!! 没有拿到 uploadUrl")
        return 1
    upload_url = docs[0]["uploadUrl"]
    print(f"  uploadUrl 长度 {len(upload_url)}")

    print("\n[2/3] PUT 到 S3")
    ok = v._upload_to_s3(upload_url, img_data)
    print(f"  上传{'成功' if ok else '失败'}")
    if not ok:
        return 1

    print("\n[3/3] POST step/completeDocUpload")
    data, code = v._sheerid_request(
        "POST", f"{base}/rest/v2/verification/{args.vid}/step/completeDocUpload")
    print(f"  HTTP {code}")
    print(json.dumps(data, ensure_ascii=False, indent=2)[:1500] if isinstance(data, dict)
          else str(data)[:600])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "doc_upload_result.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n---- 轮询 ({args.poll} × 10s) ----")
    polled = v.poll_status(attempts=args.poll, interval=10.0)
    (OUT / "poll_result.json").write_text(
        json.dumps(polled, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v2 for k, v2 in polled.items() if k != "data"},
                     ensure_ascii=False, indent=2)[:1200])
    d = polled.get("data") or {}
    if isinstance(d, dict) and d:
        print(json.dumps({k: d.get(k) for k in
                          ("currentStep", "currentState", "errorIds", "rejectionReasons",
                           "maxReviewTime", "estimatedReviewTime", "rewards")},
                         ensure_ascii=False, indent=2)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
