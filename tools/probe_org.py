"""只读探测：这个 verification 页面的院校下拉框里，目标学校在不在、组织 id 是多少。

不提交任何东西——只选国家、在院校框里打字、读下拉选项，顺手把页面自己发出的
organization 搜索响应录下来（真 id 就在响应体里）。

用法：
    python tools/probe_org.py --vid <vid> --query "Illinois Institute of Technology"
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROGRAM_ID_DEFAULT = "67c8c14f5f17a83b745e3f82"


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", required=True)
    ap.add_argument("--query", default="Illinois Institute of Technology")
    ap.add_argument("--country", default="United States")
    ap.add_argument("--program", default=PROGRAM_ID_DEFAULT)
    ap.add_argument("--headed", action="store_true")
    args = ap.parse_args()

    from camoufox.async_api import AsyncCamoufox

    url = (f"https://services.sheerid.com/verify/{args.program}/"
           f"?verificationId={args.vid}")
    captured: list[tuple[str, str]] = []

    async def on_response(resp):
        u = resp.url
        ctype = (resp.headers or {}).get("content-type", "")
        if "json" not in ctype.lower():
            return
        try:
            body = await resp.text()
        except Exception:
            return
        # 只要响应体里出现目标院校名，就是院校搜索接口——把 url 和 id/name 对都留下
        if "illinois" in body.lower() or "organization" in u.lower() or "/org" in u.lower():
            captured.append((u, body[:8000]))

    async def pick_option(page, menu_sel: str, wanted: str) -> str | None:
        for _ in range(24):
            opts = await page.query_selector_all(f"{menu_sel} div[role=option]")
            for o in opts:
                txt = ((await o.inner_text()) or "").strip()
                if txt and wanted.lower() in txt.lower():
                    await page.evaluate("el => el.click()", o)
                    return txt
            await page.wait_for_timeout(250)
        return None

    async with AsyncCamoufox(headless=not args.headed, humanize=True,
                            os="windows", locale="en-US") as browser:
        page = await browser.new_page()
        page.on("response", lambda r: asyncio.create_task(on_response(r)))
        print(f"open {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_timeout(2500)

        # 1) 国家
        await page.click("#sid-country")
        await page.wait_for_timeout(400)
        hit = await pick_option(page, "#sid-country-menu", args.country)
        print("country picked:", hit)
        await page.wait_for_timeout(800)

        # 2) 院校搜索
        disabled = await page.get_attribute("#sid-college-name", "disabled")
        print("school field disabled?", disabled is not None)
        await page.fill("#sid-college-name", "")
        await page.type("#sid-college-name", args.query, delay=70)

        opts_text: list[str] = []
        for _ in range(30):
            await page.wait_for_timeout(300)
            opts = await page.query_selector_all("#sid-org-list-menu div[role=option]")
            opts_text = [((await o.inner_text()) or "").strip() for o in opts]
            opts_text = [t for t in opts_text if t]
            if opts_text:
                break

        print(f"\n=== 下拉框返回 {len(opts_text)} 条 ===")
        for t in opts_text[:15]:
            print("   ", t.replace("\n", " | ")[:110])

        match = [t for t in opts_text if "illinois institute" in t.lower()]
        print("\n=== 含 'Illinois Institute' 的选项 ===")
        print("   ", match or "（没有 —— IIT 不在该 program 的院校列表里）")

        print("\n=== 页面发出的 organization 请求 ===")
        for u, b in captured[-6:]:
            print("  URL:", u[:150])
            ids = re.findall(r'"(?:id|idExtended)"\s*:\s*"?(\d+)"?', b)
            names = re.findall(r'"name"\s*:\s*"([^"]{3,80})"', b)
            if ids or names:
                for n, i in zip(names[:8], ids[:8]):
                    print(f"     {i:>9}  {n}")
            else:
                print("     ", b[:200].replace("\n", " "))

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
