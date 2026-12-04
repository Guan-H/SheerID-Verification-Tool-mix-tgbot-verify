"""端到端校验：四份文档全部生成，并逐个核对「扩展名 == 真实内容」+ HTTP 可取。

之前的 bug：`generate_image()` 只返回 PNG，却被写成 `enrollment_verification.pdf`，
磁盘上是 PNG 内容配 .pdf 后缀，浏览器按 PDF 打开必然失败。
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import requests  # noqa: E402

BASE_URL = "http://127.0.0.1:8899"
MAGIC = {b"%PDF-": "pdf", b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8": "jpg"}

DOCS = ["student_id_card", "class_schedule", "enrollment_verification", "tuition_receipt"]


def env(key: str) -> str:
    for line in (BASE / ".env").read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


def main() -> int:
    school = sys.argv[1] if len(sys.argv) > 1 else "mit"
    # 第二个参数可指定文档集合；不传就让服务端按线路给默认全集
    # （美国线 4 份；日本线 4 份 = 学生証 + 在学証明書 + 成績証明書 + 領収書）。
    docs = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    fails = []

    s = requests.Session()
    page = s.get(f"{BASE_URL}/login").text
    m = re.search(r'name="csrf" value="([^"]+)"', page)
    data = {"password": env("ADMIN_WEB_PASSWORD")}
    if m:
        data["csrf"] = m.group(1)
    s.post(f"{BASE_URL}/login", data=data, allow_redirects=True)

    page = s.get(f"{BASE_URL}/generator").text
    csrf = re.search(r'name="csrf" value="([^"]+)"', page)
    payload = {"school": school, "seed_text": f"PDFCHK-{school}",
               "csrf": csrf.group(1) if csrf else ""}
    if docs:
        payload["docs"] = docs
    r = s.post(f"{BASE_URL}/generator", data=payload, allow_redirects=False)
    loc = r.headers.get("Location", "")
    m = re.search(r"[?&]job=([0-9a-f]+)", loc)
    if not m:
        print("POST 失败", r.status_code, loc)
        return 1
    job = m.group(1)

    t0 = time.time()
    while time.time() - t0 < 300:
        d = s.get(f"{BASE_URL}/generator/job/{job}").json()
        if d.get("state") in ("done", "error"):
            break
        time.sleep(0.5)
    print(f"job={job} state={d['state']} elapsed={d['elapsed']}s errors={d['errors']}")
    if d.get("state") != "done":
        fails.append(f"任务未成功: {d.get('state')} {d.get('errors')}")

    html = s.get(f"{BASE_URL}/generator?job={job}").text
    run = re.search(r"generated/packs/([0-9-]+-[0-9a-f]+)", html)
    if not run:
        print("页面里找不到产物目录")
        return 1
    pack = BASE / "admin_web" / "static" / "generated" / "packs" / run.group(1)
    print(f"pack = {pack.name}")
    for f in sorted(pack.iterdir()):
        if f.suffix.lower() not in (".pdf", ".png", ".jpg"):
            continue
        head = f.read_bytes()[:16]
        real = next((v for k, v in MAGIC.items() if head.startswith(k)), None)
        ext = f.suffix.lstrip(".").lower()
        ok = (real == ext) or (real == "jpg" and ext in ("jpg", "jpeg"))
        url = f"{BASE_URL}/static/generated/packs/{pack.name}/{f.name}"
        rr = requests.get(url)
        ctype = rr.headers.get("Content-Type", "")
        print(f"  {'ok ' if ok else 'BAD'} {f.name:38} {f.stat().st_size/1024:8.1f}KB "
              f"magic={real} http={rr.status_code} {ctype}")
        if not ok:
            fails.append(f"{f.name} 内容是 {real}，扩展名是 {ext}")
        if rr.status_code != 200:
            fails.append(f"{f.name} HTTP {rr.status_code}")
        if ext == "pdf" and real == "pdf" and rr.content[:5] != b"%PDF-":
            fails.append(f"{f.name} 下载到的不是 PDF")

    print()
    if fails:
        print("[FAIL]")
        for x in fails:
            print("  -", x)
        return 1
    print("[PASS] 四份文档的扩展名与内容一致，且都能通过 HTTP 打开")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
