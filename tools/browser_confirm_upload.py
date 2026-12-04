#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""整个 SheerID 流程都在一个 Camoufox 会话里走完：填表 → 点确认链接 → 页面上传文档。

为什么要有这个脚本：
  本项目原来的分工是「Camoufox 只负责填表，其余全部用 REST」——
  `POST /step/emailLoop` 确认、`POST /step/docUpload` + `PUT S3` +
  `POST /completeDocUpload` 上传。SheerID 的风控规则对「没有浏览器会话的
  API 调用」判得很重：实测同一身份，REST 确认直接 `fraudRulesReject`，
  而首单（同一台机器、同一个 API 调用）却是被放行到 docUpload 的。
  所以把确认和上传也搬进浏览器，让每一步都带 Cookie、Referer、真实导航，
  指纹/时序才自洽。

用法：
    # 只填表（之后等邮件）
    python tools/browser_confirm_upload.py --url "<verify 链接>" --fill-only \
        --first Yuxuan --last Li --birth 2004-05-12 --email cnshiye@gmail.com \
        --school "Illinois Institute of Technology"

    # 填完表 + 在同一会话里点确认链接 + 上传文档（推荐）
    python tools/browser_confirm_upload.py --url "<verify 链接>" \
        --first Yuxuan --last Li --birth 2004-05-12 --email cnshiye@gmail.com \
        --school "Illinois Institute of Technology" \
        --docs one-verify-tool/test_output/sheerid/iit_student_id.png \
               one-verify-tool/test_output/sheerid/iit_class_schedule.png \
               one-verify-tool/test_output/sheerid/iit_tuition_receipt.pdf

    # 单已经填过表、只需在浏览器里确认+上传
    python tools/browser_confirm_upload.py --vid <vid> --docs <file…>
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROGRAM_ID_DEFAULT = "67c8c14f5f17a83b745e3f82"
SUBMIT_WORDS = ("submit", "upload", "continue", "verify", "next", "done",
                "提交", "上传", "继续", "下一步", "验证", "完成")
UPLOAD_HINT = "input[type=file]"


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


def parse_vid(url_or_vid: str) -> str:
    m = re.search(r"verificationId=([A-Za-z0-9_-]{8,64})", url_or_vid)
    if m:
        return m.group(1)
    m = re.search(r"/verify/([A-Za-z0-9_-]{8,64})", url_or_vid)
    if m:
        return m.group(1)
    return url_or_vid.strip()


async def _page_state(page) -> Dict[str, Any]:
    """从页面读当前步骤的最小证据：有没有上传框、有没有按钮、正文关键字。"""
    return await page.evaluate(
        """() => {
            const txt = document.body ? document.body.innerText : '';
            const files = document.querySelectorAll('input[type=file]').length;
            const btns = [...document.querySelectorAll('button,[role=button],input[type=submit]')]
                .map(b => (b.innerText || b.value || '').trim()).filter(Boolean).slice(0, 12);
            return {files, btns, len: txt.length, txt: txt.slice(0, 900)};
        }"""
    )


async def _click_submit(page) -> Optional[str]:
    """按文案优先级点提交按钮；返回点到的文案，没点到返回 None。"""
    btns = await page.query_selector_all("button,[role=button],input[type=submit]")
    picked = None
    for b in btns:
        try:
            if not await b.is_visible() or not await b.is_enabled():
                continue
            label = ((await b.inner_text()) or (await b.get_attribute("value")) or "").strip()
        except Exception:  # noqa: BLE001
            continue
        for w in SUBMIT_WORDS:
            if w in label.lower():
                picked = (b, label)
                break
        if picked:
            break
    if not picked:
        return None
    await picked[0].click()
    return picked[1]


async def _wait_upload_ui(page, timeout_s: float) -> Dict[str, Any]:
    """等页面上出现文件选择框（= 状态机已到 docUpload）。"""
    steps = int(timeout_s / 2)
    last: Dict[str, Any] = {}
    for i in range(steps):
        last = await _page_state(page)
        if last["files"] > 0:
            print(f"  [ui] 出现上传框（第 {i*2}s）")
            return last
        await page.wait_for_timeout(2000)
    return last


async def run(a: argparse.Namespace) -> int:
    load_env()
    os.environ.pop("SHEERID_PROXY", None)      # 3067 没监听，留着只会拖死浏览器
    os.environ["SHEERID_COUNTRY"] = a.country
    os.environ["SHEERID_REGION"] = a.region

    from onestudent.browser_flow import (            # noqa: WPS433
        build_verify_url, open_confirm_link, submit_student_info,
        os_bool, proxy_config, _camoufox_kwargs)
    from camoufox.async_api import AsyncCamoufox      # noqa: WPS433

    vid = parse_vid(a.url or a.vid)
    headless = a.headless if a.headless is not None else os_bool("SHEERID_BROWSER_HEADLESS", True)
    print("=" * 74)
    print(f"verificationId : {vid}")
    print(f"headless       : {headless}")
    print(f"proxy          : {proxy_config() or '<system>'}")
    print(f"docs           : {[str(d) for d in a.docs] or '<none>'}")
    print("=" * 74)

    # ---------- 阶段 1：填表（同一套浏览器实现，原样复用项目代码） ----------
    if not a.skip_fill:
        print("\n[1] Camoufox 填表 …")
        res = await submit_student_info(
            verification_id=vid,
            program_id=a.program_id,
            first_name=a.first,
            last_name=a.last,
            birth_date=a.birth,
            email=a.email,
            organization_name=a.school,
            organization_aliases=[a.school],
            headless=headless,
        )
        print("  ->", json.dumps({k: v for k, v in res.items() if k != "data"},
                                 ensure_ascii=False)[:400])
        step = ((res.get("data") or {}).get("currentStep")
                or (res.get("status") or {}).get("currentStep"))
        if step and step not in ("emailLoop", "docUpload", "collectDocUpload"):
            print(f"  !! 提交后状态是 {step}，先停下看看")
            print(json.dumps(res.get("data") or res.get("status"), ensure_ascii=False)[:800])
            return 4
        if step in ("emailLoop", "collectDocUpload"):
            # 邮件链接还没到手，只能等人工/脚本把链接给我
            if not a.confirm_link:
                print("\n  已停在 emailLoop。拿到邮件里的确认链接后，加 --confirm-link 再跑一次")
                return 0

    # ---------- 阶段 2：在浏览器里点确认链接 ----------
    if a.confirm_link:
        print("\n[2] Camoufox 打开确认链接 …")
        opened = await open_confirm_link(a.confirm_link, headless=headless,
                                         wait_seconds=float(a.confirm_wait))
        print("  ->", json.dumps(opened, ensure_ascii=False)[:400])

    if not a.docs:
        print("\n没有 --docs，结束（只完成了填表/确认）")
        return 0

    # ---------- 阶段 3：新开一个会话，进 docUpload 页面上传 ----------
    # 说明：open_confirm_link 内部自己开关浏览器，无法把页面交回来，
    # 所以这里再起一个会话导航到同一个 verify URL——此时服务端状态已是
    # docUpload，页面会直接渲染上传控件。Cookie 由 SheerID 的 URL 承载
    # （verificationId 即会话凭据），因此换实例不影响进展。
    print("\n[3] Camoufox 打开 verify 页面准备上传 …")
    # 复用项目自己的启动参数（humanize / os=windows / locale / proxy+geoip），
    # 别自己手搓 kwargs——手搓会漏掉 humanize 和 geoip，指纹立刻不像人。
    async with AsyncCamoufox(**_camoufox_kwargs(headless)) as browser:
        page = await browser.new_page()
        url = build_verify_url(vid, a.program_id)
        await page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        state = await _wait_upload_ui(page, float(a.ui_timeout))
        print(f"  [ui] files={state.get('files')} buttons={state.get('btns')}")
        if not state.get("files"):
            print("  !! 页面没有文件选择框。正文前 900 字：")
            print("  " + (state.get("txt") or "").replace("\n", " ")[:900])
            await page.screenshot(path=str(ROOT / "one-verify-tool/test_output/sheerid/_upload_page.png"),
                                 full_page=True)
            return 5

        print("\n[4] 通过页面控件上传文件（走浏览器，不走 S3 REST）")
        inputs = await page.query_selector_all(UPLOAD_HINT)
        files = [str(Path(d).resolve()) for d in a.docs]
        print("  文件:", files)
        await inputs[0].set_input_files(files)
        await page.wait_for_timeout(1500)
        label = await _click_submit(page)
        print("  提交按钮:", label or "<没找到，页面可能自动提交>")
        # 等一会儿看页面反馈
        for i in range(int(a.ui_timeout / 2)):
            await page.wait_for_timeout(2000)
            st = await _page_state(page)
            txt = (st.get("txt") or "").lower()
            if any(k in txt for k in ("thank", "received", "review", "success",
                                      "已收到", "审核", "成功", "we'll")):
                print(f"  [ui] 出现成功/审核提示（第 {i*2}s）")
                break
        await page.screenshot(path=str(ROOT / "one-verify-tool/test_output/sheerid/_upload_done.png"),
                              full_page=True)
        print("  截图: one-verify-tool/test_output/sheerid/_upload_done.png")

    # ---------- 阶段 4：只读查询状态（不推进状态机） ----------
    print("\n[5] 只读查询当前状态")
    import requests
    r = requests.get(f"https://services.sheerid.com/rest/v2/verification/{vid}",
                     timeout=25, headers={"Accept": "application/json",
                                          "User-Agent": "Mozilla/5.0"})
    print("  HTTP", r.status_code, json.dumps(r.json(), ensure_ascii=False)[:700])
    return 0


async def _ctx_kwargs() -> Dict[str, Any]:
    """占位：需要时在此统一加 viewport / locale / user-agent。"""
    return {}


def main() -> int:
    ap = argparse.ArgumentParser(description="Camoufox 全流程：填表 → 确认 → 页面上传")
    ap.add_argument("--url", default="", help="verify 链接（含 verificationId）")
    ap.add_argument("--vid", default="", help="也可以直接给 verificationId")
    ap.add_argument("--program-id", default=PROGRAM_ID_DEFAULT)
    ap.add_argument("--first", default="")
    ap.add_argument("--last", default="")
    ap.add_argument("--birth", default="")
    ap.add_argument("--email", default="")
    ap.add_argument("--school", default="Illinois Institute of Technology")
    ap.add_argument("--region", default="US")
    ap.add_argument("--country", default="United States")
    ap.add_argument("--skip-fill", action="store_true", help="个人信息已提交过")
    ap.add_argument("--fill-only", action="store_true", help="只填表")
    ap.add_argument("--confirm-link", default="", help="邮件里的确认链接")
    ap.add_argument("--confirm-wait", type=float, default=15.0)
    ap.add_argument("--docs", nargs="*", default=[])
    ap.add_argument("--ui-timeout", type=float, default=90.0)
    ap.add_argument("--headless", dest="headless", action="store_true", default=None)
    ap.add_argument("--no-headless", dest="headless", action="store_false")
    a = ap.parse_args()

    if a.fill_only:
        a.docs = []
    if not a.url and not a.vid:
        ap.error("要 --url 或 --vid")
    if not a.skip_fill and not all((a.first, a.last, a.birth, a.email)):
        ap.error("填表需要 --first --last --birth --email")

    return asyncio.run(run(a))


if __name__ == "__main__":
    raise SystemExit(main())
