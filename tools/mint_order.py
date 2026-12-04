#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用 Camoufox 打开 SheerID 项目入口，自动生成一个**全新的 verificationId**。

为什么需要它：
  每一次提交失败后，那张单就废了（fraudRulesReject / docReviewLimitExceeded），
  `verificationId` 无法复活。而新单原本只能靠用户从 one.google.com 点出来——
  其实 SheerID 的项目落地页 `https://services.sheerid.com/verify/<program>/`
  本身就会开一单（带 JSESSIONID 的新会话），前端随后把 verificationId 写进地址栏
  或通过 XHR 拿回来。本工具用真实浏览器走这一步并把它读出来。

用法：
    python tools/mint_order.py
    python tools/mint_order.py --redirect https://one.google.com/u/0/ai-student
    python tools/mint_order.py --headful
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROGRAM_ID = "67c8c14f5f17a83b745e3f82"
REDIRECT = "https://one.google.com/u/0/ai-student"
VID_RE = re.compile(r"(6b[0-9a-f]{22})")
CTA_WORDS = ("get started", "verify now", "start verification", "continue",
             "begin", "get verified", "i'm a student", "student",
             "开始", "继续", "验证", "立即验证", "我是学生")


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


def _find_vid(hay: str) -> str:
    m = VID_RE.search(hay or "")
    return m.group(1) if m else ""


async def mint(headful: bool, redirect: str, wait_s: float) -> Dict[str, Any]:
    from camoufox.async_api import AsyncCamoufox
    from onestudent.browser_flow import _camoufox_kwargs

    os.environ.pop("SHEERID_PROXY", None)
    url = f"https://services.sheerid.com/verify/{PROGRAM_ID}/?redirectUrl=" \
          + redirect.replace(":", "%3A").replace("/", "%2F")

    seen: List[str] = []

    async with AsyncCamoufox(**_camoufox_kwargs(not headful)) as browser:
        page = await browser.new_page()

        async def on_response(resp):
            """从响应体里捞 verificationId（前端拿到单号后会带它跳转）。"""
            try:
                if "verification" not in resp.url.lower():
                    return
                body = await resp.text()
                v = _find_vid(body)
                if v and v not in seen:
                    seen.append(v)
            except Exception:  # noqa: BLE001
                pass

        page.on("response", lambda r: asyncio.create_task(on_response(r)))

        print(f"[1] 打开项目落地页: {url[:110]} …")
        await page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        await page.wait_for_timeout(int(wait_s * 1000))

        # 地址栏 / 正文 / 已捕获的响应，三处找
        vid = _find_vid(page.url)
        if not vid:
            vid = _find_vid(await page.content())
        if not vid and seen:
            vid = seen[0]

        # 还没单号：点一个 CTA 触发建单
        if not vid:
            print("[2] 没拿到单号，尝试点 CTA …")
            btns = await page.query_selector_all("button,[role=button],a")
            for b in btns:
                try:
                    if not await b.is_visible():
                        continue
                    label = ((await b.inner_text()) or "").strip().lower()
                except Exception:  # noqa: BLE001
                    continue
                if any(w in label for w in CTA_WORDS):
                    print(f"    点: {label[:40]!r}")
                    await b.click()
                    await page.wait_for_timeout(6000)
                    vid = _find_vid(page.url) or _find_vid(await page.content())
                    if not vid and seen:
                        vid = seen[0]
                    if vid:
                        break

        title = await page.title()
        shot = ROOT / "one-verify-tool" / "test_output" / "sheerid" / "_mint_order.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        await page.screenshot(path=str(shot), full_page=True)

        out = {"ok": bool(vid), "verification_id": vid, "page_url": page.url,
               "title": title, "seen_in_responses": seen,
               "screenshot": str(shot.relative_to(ROOT))}
        print("\n" + json.dumps(out, ensure_ascii=False, indent=2))
        return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redirect", default=REDIRECT)
    ap.add_argument("--wait", type=float, default=8.0)
    ap.add_argument("--headful", action="store_true", help="显示浏览器窗口（默认 headless）")
    a = ap.parse_args()
    load_env()
    res = asyncio.run(mint(a.headful, a.redirect, a.wait))
    if res.get("ok"):
        print(f"\n新单号: {res['verification_id']}")
        print("下一步:")
        print(f"  python tools/make_pack_for_order.py --vid {res['verification_id']} --school iit")
        return 0
    print("\n!! 没拿到单号，看截图:", res.get("screenshot"))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
