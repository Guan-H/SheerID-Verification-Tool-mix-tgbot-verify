"""离线验收 `/verifications` 的「实时查进度」面板（不依赖外网/代理）。

网络被墙或代理没开时，页面只能显示「查询失败」，无法验证成功态的渲染。
这里把 `handlers.status_commands.fetch_state` 换成一份固定 JSON，用 Flask
test_client 走一遍真实路由，断言：
    · 徽标 / 进度条 / errorId 表 / 材料审核表 / md_lite 文本 / 原始 JSON
全部来自真实模板渲染，而不是拼字符串。

用法：python tools/_check_lookup_render.py
"""
from __future__ import annotations

import re
from html import unescape as html_unescape
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import handlers.status_commands as sc  # noqa: E402

FIXTURE_VID = "FIXTURE0000000001"
FIXTURE = {
    "verificationId": FIXTURE_VID,
    "currentStep": "docUpload",
    "errorIds": ["DOCUMENT_NAME_MISMATCH"],
    "locale": "en-US",
    "country": "US",
    "created": "2026-12-01T10:00:00Z",
    "updated": "2026-12-02T09:00:00Z",
    "maxReviewTime": "2 business days",
    "instantMatchAttempts": 1,
    "lastResponse": {
        "documents": [
            {"documentType": "enrollment_verification", "status": "approved"},
            {"documentType": "tuition_receipt", "status": "rejected"},
        ]
    },
}


def load_app():
    """必须按包名导入：`Flask(__name__)` 用模块的 root_path 找 templates/，
    importlib 以裸文件名加载会把 root_path 指到仓库根，导致 TemplateNotFound。"""
    from admin_web import app as mod  # noqa: WPS433
    return mod


def main() -> int:
    app_mod = load_app()
    flask_app = app_mod.app
    flask_app.config.update(TESTING=True)

    sc.fetch_state = lambda vid: FIXTURE if vid == FIXTURE_VID else None  # type: ignore[assignment]

    client = flask_app.test_client()
    with client.session_transaction() as sess:
        sess["admin"] = True
        sess["csrf"] = "test"

    html = client.get(f"/verifications?vid={FIXTURE_VID}").get_data(as_text=True)
    checks = []

    badges = re.findall(r'class="badge (ok|bad|warn)">([^<]+)<', html)
    checks.append(("步骤徽标 = ④ 上传证明材料（进行中用 warn 色）",
                   any("上传证明材料" in b and lvl == "warn" for lvl, b in badges), badges[:3]))
    steps = re.findall(r'class="step (done|active|todo)">([^<]+)<', html)
    checks.append(("进度条 6 段且第 4 段 active", len(steps) == 6 and steps[3][0] == "active", steps))
    checks.append(("errorId 表含 DOCUMENT_NAME_MISMATCH",
                   "DOCUMENT_NAME_MISMATCH" in html and "文档上的姓名与填写的不一致" in html, None))
    checks.append(("材料表：在读证明 approved 标绿",
                   bool(re.search(r'<td>在读证明</td>.*?badge ok">approved', html, re.S)), None))
    checks.append(("材料表：学费收据 rejected 标红",
                   bool(re.search(r'<td>学费收据</td>.*?badge bad">rejected', html, re.S)), None))
    checks.append(("md_lite 把 **当前步骤** 渲染成 <strong>", "<strong>当前步骤</strong>" in html, None))
    checks.append(("md_lite 把 `code` 渲染成 <code>", "<code>docUpload</code>" in html, None))
    checks.append(("原始 JSON 折叠块包含 currentStep",
                   # Jinja 会把引号转义成 &#34;，浏览器里照样显示成 "，断言前先反转义
                   '<details' in html and '"currentStep": "docUpload"' in html_unescape(html), None))
    checks.append(("未出现 Markdown 原样双星号", "**当前步骤**" not in html, None))
    checks.append(("本地库无此单时给出说明", "本地库无此单" in html, None))

    ok = True
    for name, passed, extra in checks:
        print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f"  {extra}" if (extra and not passed) else ""))
        ok = ok and passed

    bad = client.get("/verifications?vid=%E4%B8%8D%E6%98%AF%E5%8D%95%E5%8F%B7").get_data(as_text=True)
    hit = "没认出 verificationId" in bad
    print(f"[{'PASS' if hit else 'FAIL'}] 无单号的输入给出用法提示")
    ok = ok and hit

    print("\n[PASS] 实时查进度面板（成功态渲染）" if ok else "\n[FAIL] 见上面未通过项")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
