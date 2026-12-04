"""只读：把 verify 页面在浏览器里打开，导出版面文字与关键字段。

用途：确认这一单「申报的是哪所学校」「当前停在哪个步骤」，不改动任何状态。
用法：python tools/read_verify_page.py --vid <vid>
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROGRAM_ID_DEFAULT = "67c8c14f5f17a83b745e3f82"


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", required=True)
    ap.add_argument("--program", default=PROGRAM_ID_DEFAULT)
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--shot", default="")
    args = ap.parse_args()

    from camoufox.async_api import AsyncCamoufox

    url = (f"https://services.sheerid.com/verify/{args.program}/"
           f"?verificationId={args.vid}")
    async with AsyncCamoufox(headless=not args.headed, humanize=True,
                             os="windows", locale="en-US") as browser:
        page = await browser.new_page()
        print("open", url)
        await page.goto(url, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_timeout(3500)

        text = await page.inner_text("body")
        print("\n=== 页面文字（前 1600 字） ===")
        print(text[:1600])

        # 常见字段探测
        print("\n=== 表单控件 ===")
        for sel in ("#sid-country", "#sid-college-name", "#sid-org-list-menu",
                    "input[type=file]", "button[type=submit]"):
            cnt = len(await page.query_selector_all(sel))
            print(f"  {sel:24} x{cnt}")

        if args.shot:
            await page.screenshot(path=args.shot, full_page=True)
            print("\nshot ->", args.shot)

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
