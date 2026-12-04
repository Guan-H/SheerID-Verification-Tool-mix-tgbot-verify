# -*- coding: utf-8 -*-
"""审核 Google One 提交链路的一致性（不联网）。

做法：把 SheerIDVerifier 的网络调用替换成录制器，跑一遍真实的
`verify()`，然后对“申报内容 vs 生成的文档”逐项断言：

  1. organization.name 与文档里出现的学校名一致
  2. 邮箱域名与申报机构的 email_domain 一致
  3. 学生 ID 符合该校真实格式
  4. 上传文件名与文档内容一致
  5. 文档里不出现任何其它学校名（旧实现的致命错误）

用法：
    .\\venv\\Scripts\\python.exe tools\\audit_sheerid_alignment.py [school_id]
输出：按项打印 PASS/FAIL，退出码非 0 表示有 FAIL。
"""
from __future__ import annotations

import io
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from one import config                                    # noqa: E402
from one.sheerid_verifier import SheerIDVerifier, SCHOOL_UNIVERSITY, DOC_TYPE  # noqa: E402
from one import img_generator                             # noqa: E402
from utils import document_templates as dt                # noqa: E402
from utils import university_registry as ureg            # noqa: E402

OUT = BASE / "one-verify-tool" / "test_output" / "final"
OUT.mkdir(parents=True, exist_ok=True)

OTHER_SCHOOLS = [
    "Massachusetts Institute of Technology", "MIT", "Stanford University",
    "University of California", "Berkeley", "Carnegie Mellon University",
    "New York University", "University of Michigan", "Georgia Institute of Technology",
]

results: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((bool(ok), name, detail))


def main() -> int:
    school_id = sys.argv[1] if len(sys.argv) > 1 else config.DEFAULT_SCHOOL_ID
    verifier = SheerIDVerifier("0123456789abcdef01234567")

    captured: dict = {}
    calls: list[tuple[str, str]] = []

    def fake_request(method, url, body=None):
        calls.append((method, url.split("/step/")[-1] if "/step/" in url else url.rsplit("/", 1)[-1]))
        if url.endswith("/step/collectStudentPersonalInfo"):
            captured["payload"] = body
            return {"currentStep": "docUpload"}, 200
        if url.endswith("/step/docUpload"):
            captured["files"] = body.get("files")
            return {"currentStep": "docUpload",
                    "documents": [{"uploadUrl": "https://dry-run.invalid/upload"}]}, 200
        if url.endswith("/step/completeDocUpload"):
            return {"currentStep": "pendingReview", "redirectUrl": "https://dry-run.invalid/done"}, 200
        return {"currentStep": "pendingReview"}, 200

    original_generate = img_generator.generate_image

    def spy_generate(first, last, school=None, doc_type=None, university_key=None):
        captured["html"] = img_generator.generate_html(first, last, doc_type=doc_type,
                                                       university_key=university_key)
        captured["university_key"] = university_key
        captured["doc_type"] = doc_type
        data = original_generate(first, last, school, doc_type=doc_type,
                                 university_key=university_key)
        captured["png"] = data
        return data

    verifier._sheerid_request = fake_request            # type: ignore[assignment]
    verifier._upload_to_s3 = lambda url, data: True     # type: ignore[assignment]
    verifier.poll_status = lambda **kw: {"final": True, "step": "pendingReview",
                                         "data": {}, "history": []}  # type: ignore[assignment]

    import one.sheerid_verifier as sv
    sv.generate_image = spy_generate                    # type: ignore[assignment]

    result = verifier.verify(first_name="Michael", last_name="Turner", school_id=school_id)

    payload = captured.get("payload") or {}
    html = captured.get("html") or ""
    png = captured.get("png") or b""
    org = (payload.get("organization") or {})
    declared = org.get("name", "")
    email = payload.get("email", "")
    keystr = captured.get("university_key") or ""
    spec = ureg.get(keystr)

    print("=" * 78)
    print("申报内容")
    print("=" * 78)
    print(f"  verification_id : {verifier.verification_id}")
    print(f"  organization    : id={org.get('id')}  name={declared}")
    print(f"  email           : {email}")
    print(f"  country/locale  : {payload.get('country')} / {payload.get('locale')}")
    print(f"  birthDate       : {payload.get('birthDate')}")
    print(f"  上报文件名      : {(captured.get('files') or [{}])[0].get('fileName')}")
    print(f"  文档机构 key    : {keystr}  → {spec.legal_name if spec else '(未知)'}")
    print(f"  文档类型        : {getattr(captured.get('doc_type'), 'value', captured.get('doc_type'))}")
    print(f"  PNG 大小        : {len(png) / 1024:.1f} KB")
    print(f"  调用序列        : {calls}")
    print(f"  verify() 结果   : success={result.get('success')} pending={result.get('pending')}")

    # ---- 断言 1：文档机构 == 申报机构 ----
    if spec:
        in_doc = spec.legal_name in html or spec.short_name in html
        check(in_doc, "文档机构 == 申报机构",
              f"文档含 '{spec.legal_name}' / '{spec.short_name}': {in_doc}；申报 '{declared}'")
    else:
        check(False, "文档机构 == 申报机构", f"university_key='{keystr}' 不在注册表")

    # ---- 断言 2：邮箱域名 ----
    if spec:
        check(email.lower().endswith("@" + spec.domain.lower()),
              "邮箱域名 == 申报机构域名",
              f"{email} 应属于 @{spec.domain}")
        ok_fmt = bool(spec.email_pattern and re.fullmatch(
            re.escape(spec.email_pattern.split("@")[0]).replace("abc1234", r"[a-z]{3}\d{3,4}") + r"@" + re.escape(spec.domain),
            email))
        check(ok_fmt, "邮箱格式符合该校真实规则", f"参考格式 {spec.email_pattern}")

    # ---- 断言 3：学号格式（文档里嵌入的 ID）----
    if spec:
        ids = re.findall(r"\b(9\d{8})\b", html)
        psu_ok = bool(re.fullmatch(spec.student_id_regex, ids[0])) if ids else False
        check(bool(ids) and psu_ok, "学号符合该校真实格式",
              f"抓到 {ids[:3]}，规则 {spec.student_id_regex}")

    # ---- 断言 4：文件名与内容一致 ----
    fname = (captured.get("files") or [{}])[0].get("fileName", "")
    check(fname == f"{DOC_TYPE.value}.png", "上传文件名 == 文档类型",
          f"{fname} vs {DOC_TYPE.value}.png")

    # ---- 断言 5：文档里不出现其它学校 ----
    foreign = [s for s in OTHER_SCHOOLS if s in html]
    check(not foreign, "文档不含其它学校名", f"命中: {foreign}")

    # ---- 断言 6：组织 id 仍是 config 里的真实校区 ----
    check(str(org.get("id")) == str(school_id), "organization.id 未被替换",
          f"{org.get('id')} == {school_id}")

    print()
    print("=" * 78)
    print("断言结果")
    print("=" * 78)
    fails = 0
    for ok, name, detail in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
        if detail:
            print(f"         {detail}")
        fails += 0 if ok else 1

    if png:
        p = OUT / f"_sheerid_submit_{keystr}.png"
        p.write_bytes(png)
        print(f"\n  待提交文档已存: {p}")
    print(f"\n  {'[PASS]' if fails == 0 else '[FAIL]'} {len(results) - fails}/{len(results)} 项通过")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
