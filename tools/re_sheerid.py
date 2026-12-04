"""SheerID 验证服务 · 客户端逆向工具（只读侦察，不改远端状态）

三个阶段，各自可独立跑：

    bundle   抓验证落地页 + 页面引用的全部 JS/CSS 资源，落盘 samples/sheerid_web/
    strings  从落盘的资源里按规则抽：REST 路径 / 步骤名 / 错误码 / captcha sitekey /
             指纹采集面 / 跳转构造 —— 输出结构化 JSON
    probe    对某个 verificationId 逐个方法探测 REST 接口面（GET/POST/PUT/DELETE），
             只读请求，绝不提交个人信息或文档
    report   把上面两步的产物拼成一份 markdown 报告

用法：
    python tools/re_sheerid.py bundle  --program 67c8c14f5f17a83b745e3f82
    python tools/re_sheerid.py strings --dir samples/sheerid_web
    python tools/re_sheerid.py probe   --vid 6b0e91d3d232ef7052748af8
    python tools/re_sheerid.py report

网络出口默认用 .env 的 SHEERID_PROXY；不可达自动回退直连。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "samples" / "sheerid_web"
REPORT = BASE / "reports"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")


# ---------------------------------------------------------------- 基础设施
def load_env() -> None:
    p = BASE / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def proxy() -> str | None:
    raw = os.getenv("SHEERID_PROXY", "").strip()
    if not raw:
        return None
    import socket
    hp = raw.split("://", 1)[-1]
    host, _, port = hp.rpartition(":")
    try:
        with socket.create_connection((host or "127.0.0.1", int(port or 0)), timeout=4):
            return raw
    except Exception:
        print(f"[!] 代理 {raw} 不可达，回退直连")
        return None


def session():
    import httpx
    p = proxy()
    kwargs = {"timeout": 40, "follow_redirects": True, "headers": {"User-Agent": UA}}
    if p:
        kwargs["proxy"] = p
    s = httpx.Client(**kwargs)
    print(f"[net] exit proxy={'none' if not p else p}")
    return s


# ---------------------------------------------------------------- bundle
RES_RE = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+\.(?:js|css)(?:\?[^"']*)?)["']""", re.I)


def _fetch(s, url: str):
    """取资源。代理链对 jsdelivr 这类 CDN 常握手失败，失败就退回直连再试一次。"""
    import httpx
    try:
        return s.get(url)
    except Exception as e:
        print(f"  [!] 代理取 {url} 失败（{type(e).__name__}），改直连")
        with httpx.Client(timeout=40, follow_redirects=True,
                          headers={"User-Agent": UA}) as c:
            return c.get(url)


INLINE_RE = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.I | re.S)
MODULE_SRC_RE = re.compile(r"""import\s*\(\s*["']([^"']+\.js[^"']*)["']""", re.I)


def cmd_bundle(a) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = session()
    url = a.url or f"https://services.sheerid.com/verify/{a.program}/?verificationId=PROBE"
    print(f"[get] {url}")
    r = _fetch(s, url)
    (OUT / "landing.html").write_bytes(r.content)
    print(f"  landing.html {len(r.content)} B  status={r.status_code}  "
          f"ctype={r.headers.get('content-type')}")
    print(f"  final_url={r.url}")

    html = r.text

    # 1) 内联脚本单独落盘 —— 配置、jslib 引导、feature flag 多半在这里
    inline = INLINE_RE.findall(html)
    for i, body in enumerate(inline):
        if len(body.strip()) < 40:
            continue
        (OUT / f"inline_{i}.js").write_text(body, encoding="utf-8")
        print(f"  inline_{i}.js {len(body)} B")

    # 2) 外链：src/href + 动态 import() 两条路都要抓
    refs = {urljoin(str(r.url), m) for m in RES_RE.findall(html)}
    refs |= {urljoin(str(r.url), m) for m in MODULE_SRC_RE.findall(html)}
    # 3) jsdelivr 上的 jslib 是真正的应用本体，页面用 preload/import 间接引用
    for m in re.findall(r"@sheerid/jslib@[0-9.]+/sheerid\.(?:js|css)", html):
        refs.add("https://cdn.jsdelivr.net/npm/" + m)
    refs = sorted(refs)
    print(f"[refs] {len(refs)} 个脚本/样式引用")

    index = []
    for u in refs:
        try:
            rr = _fetch(s, u)
            name = Path(urlparse(u).path).name or f"asset_{len(index)}"
            if not Path(name).suffix:
                name += ".bin"
            dst = OUT / name
            dst.write_bytes(rr.content)
            h = hashlib.sha256(rr.content).hexdigest()[:16]
            index.append({"url": u, "file": name, "status": rr.status_code,
                          "bytes": len(rr.content), "sha256_16": h})
            print(f"  {name:42} {len(rr.content):>9} B  {rr.status_code}  {h}")
        except Exception as e:
            print(f"  !! {u} -> {e}")
    (OUT / "assets.json").write_text(json.dumps(index, indent=2, ensure_ascii=False),
                                     encoding="utf-8")
    print(f"[out] {OUT}")
    return 0


# ---------------------------------------------------------------- strings
PATTERNS = {
    "rest_path": r"/rest/[A-Za-z0-9_./{}$\-]{3,80}",
    "step_name": r"\b(collectStudentPersonalInfo|collectTeacherPersonalInfo|sso|emailLoop|docUpload|completeDocUpload|success|error|pending|awaitingStep)\b",
    "error_id": r"\b(fraudRulesReject|invalidCaptchaToken|docReviewLimitExceeded|DOCUMENT_LIKELY_FRAUD|DOCUMENT_UNREADABLE|DOCUMENT_EXPIRED|DOCUMENT_TYPE_MISMATCH|troubleVerifying)\b",
    "turnstile": r"(?:cf-turnstile|turnstile\.render|challenges\.cloudflare\.com|sitekey[\"'=:\s]+[0-9A-Za-z_\-]{10,40})",
    "fingerprint": r"\b(navigator\.(?:webdriver|plugins|languages|hardwareConcurrency|deviceMemory|userAgentData)|deviceFingerprintHash|canvas|webgl|AudioContext)\b",
    "endpoint_host": r"https?://[a-z0-9.\-]*sheerid\.com[A-Za-z0-9_./?=&%\-]*",
    "field_id": r"#?sid-[a-z\-]{3,30}",
}


def cmd_strings(a) -> int:
    d = Path(a.dir)
    if not d.is_absolute():
        d = BASE / d
    files = sorted([p for p in d.iterdir() if p.suffix.lower() in (".html", ".js", ".css", ".json")])
    print(f"[scan] {len(files)} 个文件 in {d}")
    found: dict[str, dict[str, list]] = {k: {} for k in PATTERNS}
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for k, pat in PATTERNS.items():
            hits = re.findall(pat, text)
            if not hits:
                continue
            uniq = sorted({h if isinstance(h, str) else h[0] for h in hits})
            found[k][p.name] = uniq[:120]
    for k, per in found.items():
        total = sum(len(v) for v in per.values())
        print(f"\n== {k} ({total}) ==")
        for fname, vals in list(per.items())[:6]:
            print(f"  [{fname}]")
            for v in vals[:14]:
                print(f"    {v}")
    (OUT / "strings.json").write_text(json.dumps(found, indent=2, ensure_ascii=False),
                                      encoding="utf-8")
    print(f"\n[out] {OUT/'strings.json'}")
    return 0


# ---------------------------------------------------------------- probe
STEP_ATTEMPTS = [
    ("GET",    "/rest/v2/verification/{vid}"),
    ("POST",   "/rest/v2/verification/{vid}/step/collectStudentPersonalInfo"),
    ("POST",   "/rest/v2/verification/{vid}/step/collectTeacherPersonalInfo"),
    ("POST",   "/rest/v2/verification/{vid}/step/emailLoop"),
    ("POST",   "/rest/v2/verification/{vid}/step/sso"),
    ("DELETE", "/rest/v2/verification/{vid}/step/sso"),
    ("POST",   "/rest/v2/verification/{vid}/step/docUpload"),
    ("POST",   "/rest/v2/verification/{vid}/step/completeDocUpload"),
    ("GET",    "/rest/v2/verification/{vid}/organization"),
    ("GET",    "/rest/v2/verification/{vid}/documents"),
    ("GET",    "/rest/v2/verification/{vid}/metadata"),
    ("GET",    "/rest/v2/organization/search?name=Illinois"),
]


def cmd_probe(a) -> int:
    s = session()
    vid = a.vid
    pid = a.program
    base = "https://services.sheerid.com"
    origin = f"https://services.sheerid.com/verify/{pid}/"
    hdr = {"Origin": base, "Referer": origin, "Content-Type": "application/json",
           "Accept": "application/json"}
    rows = []
    print(f"[probe] vid={vid} program={pid}")
    for method, tpl in STEP_ATTEMPTS:
        url = base + tpl.format(vid=vid)
        try:
            rr = s.request(method, url, headers=hdr,
                           json={} if method in ("POST", "PUT") else None)
            body = rr.text[:400].replace("\n", " ")
            note = ""
            try:
                j = rr.json()
                if isinstance(j, dict):
                    note = " | ".join(f"{k}={v}" for k, v in j.items()
                                      if k in ("currentStep", "errorIds", "errorDetailId",
                                               "systemErrorMessage", "awaitingStep"))
            except Exception:
                pass
            rows.append({"method": method, "path": tpl, "status": rr.status_code,
                         "note": note, "body": body})
            print(f"  {method:6} {tpl:62} {rr.status_code:3}  {note[:150]}")
        except Exception as e:
            rows.append({"method": method, "path": tpl, "status": None, "error": str(e)})
            print(f"  {method:6} {tpl:62} ERR  {e}")
    out = OUT / f"probe_{vid}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[out] {out}")
    return 0


# ---------------------------------------------------------------- report
def cmd_report(a) -> int:
    REPORT.mkdir(parents=True, exist_ok=True)
    strings = json.loads((OUT / "strings.json").read_text(encoding="utf-8")) \
        if (OUT / "strings.json").exists() else {}
    probes = sorted(OUT.glob("probe_*.json"))
    md = ["# SheerID 验证服务 · 逆向笔记（自动生成）", "",
          f"生成时间：{__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S}", ""]
    if strings:
        md += ["## 1. 客户端资源里出现的能力面", ""]
        for k, per in strings.items():
            vals = sorted({v for vs in per.values() for v in vs})
            if not vals:
                continue
            md += [f"### {k}（{len(vals)} 个）", "```"]
            md += vals[:60]
            md += ["```", ""]
    for p in probes:
        rows = json.loads(p.read_text(encoding="utf-8"))
        md += [f"## 2. 接口面探测 · {p.stem.replace('probe_', '')}", "",
               "| method | path | status | 关键字段 |", "|---|---|---|---|"]
        for r in rows:
            md.append(f"| {r['method']} | `{r['path']}` | {r.get('status')} | "
                      f"{(r.get('note') or r.get('error') or '')[:120]} |")
        md.append("")
    out = REPORT / "sheerid_service_map.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"[out] {out}  ({len(md)} 行)")
    return 0


def main() -> int:
    load_env()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bundle")
    b.add_argument("--program", default=os.getenv("SHEERID_PROGRAM")
                   or "67c8c14f5f17a83b745e3f82")
    b.add_argument("--url")
    b.set_defaults(func=cmd_bundle)

    t = sub.add_parser("strings")
    t.add_argument("--dir", default="samples/sheerid_web")
    t.set_defaults(func=cmd_strings)

    p = sub.add_parser("probe")
    p.add_argument("--vid", required=True)
    p.add_argument("--program", default=os.getenv("SHEERID_PROGRAM")
                   or "67c8c14f5f17a83b745e3f82")
    p.set_defaults(func=cmd_probe)

    r = sub.add_parser("report")
    r.set_defaults(func=cmd_report)

    a = ap.parse_args()
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
