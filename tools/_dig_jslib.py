"""深挖 jslib 的结构性线索：REST 前缀、captcha 实现、指纹采集、状态机字面量。"""
from __future__ import annotations

import pathlib
import re

P = pathlib.Path(__file__).resolve().parent.parent / "samples" / "sheerid_web" / "sheerid.js"
t = P.read_text(encoding="utf-8", errors="ignore")
print("file", P.name, "len", len(t))

PATTERNS = [
    ("v2 路径", r"[A-Za-z0-9_./{}$\-]{0,30}/v2/[A-Za-z0-9_./{}$\-]{0,45}"),
    ("captcha 词", r"[A-Za-z]*captcha[A-Za-z]*"),
    ("captcha 供应商", r"turnstile|recaptcha|hcaptcha|friendlycaptcha|cloudflare"),
    ("key 字面量", r"(?:apiKey|publicKey|site[Kk]ey|licenseKey)"),
    ("verificationId", r"verificationId"),
    ("step 字面量", r'"([a-zA-Z]{3,28}Info|sso|emailLoop|docUpload|completeDocUpload|idCheckLoop|pending|success|error)"'),
    ("拼装片段", r'"[a-z]+/"\s*\+|"\s*\+\s*[a-zA-Z_$][\w$.]{2,20}\s*\+\s*"/'),
    ("fetch/xhr", r"\bfetch\(|\.open\(\s*[\"'](?:GET|POST|PUT|DELETE)"),
    ("状态字段", r"(?:awaitingStep|currentStep|errorIds|errorDetailId|instantMatchAttempts|availableStatuses|canResendEmailLoop|maxReviewTime|estimatedReviewTime)"),
    ("指纹面", r"navigator\.\w+|screen\.\w+|Intl\.|timezone|userAgentData|hardwareConcurrency|deviceMemory"),
]

for label, pat in PATTERNS:
    hits = re.findall(pat, t, re.I)
    uniq = sorted({h if isinstance(h, str) else h[0] for h in hits})
    print(f"\n== {label} ({len(uniq)}) ==")
    for h in uniq[:24]:
        print("   ", h[:130])

print("\n== 上下文：captcha 附近 300 字符 ==")
for m in list(re.finditer(r"captcha", t, re.I))[:6]:
    s = max(0, m.start() - 150)
    print("---")
    print(t[s:m.start() + 150].replace("\n", " ")[:300])

print("\n== 上下文：fraudRulesReject 附近 ==")
for m in list(re.finditer(r"fraudRulesReject|docReviewLimitExceeded", t))[:4]:
    s = max(0, m.start() - 220)
    print("---")
    print(t[s:m.start() + 220].replace("\n", " ")[:440])
