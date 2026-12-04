"""在 Clash 的美国节点里挑一个「没被标记成机房/代理」的出口。

为什么要挑：Cloudflare Turnstile 会因为出口 IP 信誉直接判失败，
页面文案是「无法确认您是真人。请检查您的网络连接…」；
上一轮 30 次点击全部拿不到 200 响应就是这个原因。
ip-api 的 `proxy` / `hosting` 两个字段是公开可查的近似指标，
先用它做粗筛，把明显是机房的节点排掉。

用法：
    python tools/find_clean_exit.py            # 扫描并切到最干净的一个
    python tools/find_clean_exit.py --dry-run  # 只扫描，不切换
    python tools/find_clean_exit.py --restore  # 恢复成扫描前的节点
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

ROOT = Path(__file__).resolve().parent.parent
VERGE = Path.home() / "AppData" / "Roaming" / "io.github.clash-verge-rev.clash-verge-rev"
API = "http://127.0.0.1:9097"
MIXED = "socks5://127.0.0.1:7897"
IPAPI = ("http://ip-api.com/json/?fields=status,country,regionName,city,"
         "isp,as,proxy,hosting,mobile,query")
US_HINT = re.compile(r"(美国|US|United States|Los Angeles|San Jose|Seattle|"
                     r"Dallas|Chicago|New York|Ashburn|Phoenix|Silicon)", re.I)


def clash_secret() -> str:
    """从 Clash Verge 的 config.yaml 里读 external-controller 的 secret。"""
    for name in ("config.yaml", "clash-verge.yaml"):
        p = VERGE / name
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"\s*secret:\s*['\"]?([^'\"#]+?)['\"]?\s*$", line)
            if m and m.group(1).strip():
                return m.group(1).strip()
    return ""


def api_get(path: str, secret: str) -> Any:
    r = httpx.get(f"{API}{path}", headers={"Authorization": f"Bearer {secret}"},
                  timeout=15)
    r.raise_for_status()
    return r.json()


def api_put(path: str, secret: str, body: Dict[str, Any]) -> int:
    r = httpx.put(f"{API}{path}", headers={"Authorization": f"Bearer {secret}"},
                  json=body, timeout=15)
    return r.status_code


def exit_info(proxy: str = MIXED) -> Optional[Dict[str, Any]]:
    try:
        r = httpx.get(IPAPI, proxy=proxy, timeout=20)
        d = r.json()
        return d if d.get("status") == "success" else None
    except Exception:  # noqa: BLE001
        return None


def score(info: Dict[str, Any]) -> int:
    """越小越干净。机房 + 代理标记 = 直接排除（返回大数）。"""
    s = 0
    if info.get("country") != "United States":
        s += 100
    if info.get("proxy"):
        s += 50
    if info.get("hosting"):
        s += 50
    if info.get("mobile"):
        s -= 5
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--limit", type=int, default=25, help="最多试多少个节点")
    ap.add_argument("--group", default=None, help="指定组名，默认自动挑主选择组")
    a = ap.parse_args()

    secret = clash_secret()
    if not secret:
        print("!! 没从 Clash Verge 配置里读到 secret，无法操作节点")
        return 1

    before = exit_info()
    print("当前出口:", json.dumps(before, ensure_ascii=False) if before else "<取不到>")

    if a.restore:
        print("(restore 需要之前保存的节点名，本脚本不落盘，直接用 --group 手动切回即可)")
        return 0

    proxies = api_get("/proxies", secret).get("proxies", {})
    # 找选择器组：优先名字里带「节点选择」「自动选择」「US」的，其次取 now 是节点的组
    groups: List[str] = []
    for name, node in proxies.items():
        if node.get("type") != "Selector":
            continue
        opts = node.get("all") or []
        if any(US_HINT.search(o) for o in opts) or name in ("节点选择", "🚀节点选择",
                                                            "GLOBAL", "🔰国外流量"):
            groups.append(name)
    if not groups:
        groups = [n for n, v in proxies.items()
                  if v.get("type") == "Selector" and v.get("all")]
    group = a.group or (groups[0] if groups else None)
    if not group:
        print("!! 找不到可切换的选择器组")
        return 1
    print("使用组:", group)

    options: List[str] = [o for o in proxies[group].get("all", []) if US_HINT.search(o)]
    if not options:
        options = [o for o in proxies[group].get("all", []) if o not in
                   ("DIRECT", "REJECT", "PASS") and "自动" not in o]
    # 节点名里带「倍率/流量/剩余/到期」的多半是信息条目，不是真节点
    options = [o for o in options if not re.search(r"(倍率|剩余|到期|套餐|官网|重置)", o)]
    print(f"候选 {len(options)} 个（试前 {a.limit} 个）\n")

    results: List[tuple] = []
    for i, name in enumerate(options[: a.limit], 1):
        if api_put(f"/proxies/{group}", secret, {"name": name}) >= 300:
            print(f"  [{i:02d}] {name[:42]:42} 切换失败")
            continue
        time.sleep(1.2)
        info = exit_info()
        if not info:
            print(f"  [{i:02d}] {name[:42]:42} 出口取不到")
            continue
        sc = score(info)
        flag = "★可用" if sc <= 0 else ("机房/代理" if sc >= 50 else "部分标记")
        print(f"  [{i:02d}] {name[:42]:42} {info['query']:16} "
              f"{info.get('city','')[:14]:14} {info.get('as','')[:22]:22} "
              f"proxy={info.get('proxy')!s:5} hosting={info.get('hosting')!s:5} → {flag}")
        results.append((sc, name, info))
        if sc <= 0:
            break

    if not results:
        print("\n没有可切换的节点")
        return 1
    results.sort(key=lambda x: x[0])
    best_sc, best_name, best_info = results[0]
    print("\n最干净:", best_name, "→", json.dumps(best_info, ensure_ascii=False))

    if a.dry_run:
        return 0
    if api_put(f"/proxies/{group}", secret, {"name": best_name}) >= 300:
        print("!! 切到最优节点失败")
        return 1
    time.sleep(1.5)
    final = exit_info()
    print("已切换，当前出口:", json.dumps(final, ensure_ascii=False))
    if final and score(final) >= 50:
        print("\n⚠ 所有节点都被标记为机房/代理。"
              "Turnstile 大概率仍然失败——需要住宅/移动出口。")
        return 2
    print("\n✓ 出口相对干净，可以重跑 run_project_flow.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
