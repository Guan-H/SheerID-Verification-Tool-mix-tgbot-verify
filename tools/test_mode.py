"""`/us` `/jp` 模式切换的自检（在临时副本上跑，绝不动真实 .env）。

验证四件事：
1. 三种模式都能把 5 个键写对；
2. 其它键（邮箱、密码、数据库）原样保留；
3. 中文值以 UTF-8 正确落盘（回读不出现 mojibake）；
4. 重复执行幂等（不产生重复键），且真实 .env 的哈希不变。
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from handlers.status_commands import _MODE_PRESETS, apply_mode  # noqa: E402

REAL = BASE / ".env"
KEYS = list(_MODE_PRESETS["us"].keys())
PROTECTED = ("GMAIL_USER", "GMAIL_APP_PASSWORD", "SHEERID_EMAIL", "BOT_TOKEN",
             "MYSQL_HOST", "MYSQL_PORT", "ADMIN_WEB_PASSWORD")


def env_map(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if "=" in s and not s.startswith("#"):
            k, v = s.split("=", 1)
            out.setdefault(k.strip(), []).append(v)
    return out


def main() -> int:
    if not REAL.exists():
        print("!! 找不到 .env")
        return 1
    before = hashlib.sha256(REAL.read_bytes()).hexdigest()

    tmpdir = Path(tempfile.mkdtemp(prefix="mode_"))
    tmp = tmpdir / ".env"
    shutil.copy2(REAL, tmp)
    original = env_map(tmp.read_text(encoding="utf-8"))

    fails = []

    for mode in ("us", "jp", "in"):
        preset = apply_mode(mode, tmp)
        text = tmp.read_text(encoding="utf-8")
        got = env_map(text)

        for k, v in preset.items():
            vals = got.get(k, [])
            if len(vals) != 1:
                fails.append(f"[{mode}] {k} 出现 {len(vals)} 次（应为 1）")
            elif vals[0] != v:
                fails.append(f"[{mode}] {k} = {vals[0]!r}（应为 {v!r}）")

        for k in PROTECTED:
            if k in original and got.get(k) != original[k]:
                fails.append(f"[{mode}] 受保护键 {k} 被改动了")

        if mode == "jp":
            if "立命館大学" not in text:
                fails.append("[jp] 中文值写坏或丢失（立命館大学 不在文件里）")
        if mode == "in":
            if "Indian Institute of Technology Bombay" not in text:
                fails.append("[in] SHEERID_SCHOOL 没落到 .env")
            if got["SHEERID_REGION"][0] != "IN" or got["SHEERID_COUNTRY"][0] != "India":
                fails.append("[in] REGION/COUNTRY 不对")
        if "\ufffd" in text:
            fails.append(f"[{mode}] 文件里出现替换字符 U+FFFD，编码已损坏")

        print(f"[{mode}] 写出 {len(preset)} 键 → REGION={got['SHEERID_REGION'][0]} "
              f"COUNTRY={got['SHEERID_COUNTRY'][0]} SCHOOL={got['SHEERID_SCHOOL'][0] or '(空)'}")

    # 幂等：再跑一次 us，键数量不应变化
    n1 = len(env_map(tmp.read_text(encoding="utf-8"))["SHEERID_REGION"])
    apply_mode("us", tmp)
    n2 = len(env_map(tmp.read_text(encoding="utf-8"))["SHEERID_REGION"])
    if (n1, n2) != (1, 1):
        fails.append(f"[idem] SHEERID_REGION 计数 {n1} -> {n2}（应为 1 -> 1）")
    print(f"[idem] 重复执行后 SHEERID_REGION 计数 {n1} -> {n2}")

    after = hashlib.sha256(REAL.read_bytes()).hexdigest()
    if before != after:
        fails.append("真实 .env 被改动了（本测试只该动临时副本）")
    print(f"[safe] 真实 .env 哈希 {'未变' if before == after else '变了'}")

    shutil.rmtree(tmpdir, ignore_errors=True)

    if fails:
        print("\n[FAIL]")
        for f in fails:
            print("  -", f)
        return 1
    print("\n[PASS] 模式切换自检（us/jp/in）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
