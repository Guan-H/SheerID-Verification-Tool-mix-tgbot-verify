#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 Clash Verge 的出口切到美国节点，并验证 egress 真的变成 US。

背景：SheerID 用「申报美国大学 + 出口 IP 国家」做交叉校验。本机先前经 Clash
默认节点出去落在东京（85.234.83.37 / AS199524 G-Core），三次提交全部
fraudRulesReject。本工具通过 mihomo 的 external-controller REST API
（127.0.0.1:9097，secret 从 config.yaml 读）切换 Selector 组的节点。

用法:
    python tools/clash_us.py list              # 列出策略组与各组当前节点
    python tools/clash_us.py nodes 美国        # 列出名字里含关键字的节点
    python tools/clash_us.py use 美国          # 切到第一个匹配的节点并验 IP
    python tools/clash_us.py ip                # 只看当前出口 IP
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

API = "http://127.0.0.1:9097"
CONF_DIR = Path.home() / "AppData" / "Roaming" / "io.github.clash-verge-rev.clash-verge-rev"
# 这些关键字用来识别「美国节点」；Clash 订阅里常见写法都覆盖到
US_HINTS = ("美国", "US", "UNITED STATES", "AMERICA", "洛杉矶", "LA", "SJC",
            "SAN JOSE", "SEATTLE", "SEA", "NYC", "NEW YORK", "DALLAS", "DAL",
            "ASHBURN", "ASH", "CHICAGO", "CHI", "MIAMI", "MIA", "PHOENIX", "PHX")
# 策略组里这些都是「真出口」所在的组，其它（如 GLOBAL/自动测速）也可能要切
SKIP_TYPES = {"Direct", "Reject", "Compatible", "Pass"}


def _secret() -> str:
    for name in ("config.yaml", "clash-verge.yaml"):
        p = CONF_DIR / name
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"\s*secret:\s*(\S+)\s*$", line)
            if m:
                return m.group(1).strip("'\"")
    return ""


def _hdr() -> Dict[str, str]:
    return {"Authorization": f"Bearer {_secret()}", "Content-Type": "application/json"}


def _get(path: str) -> Any:
    r = requests.get(API + path, headers=_hdr(), timeout=10)
    r.raise_for_status()
    return r.json()


def proxies() -> Dict[str, Dict]:
    return _get("/proxies").get("proxies", {})


def groups(d: Dict[str, Dict]) -> List[str]:
    return [k for k, v in d.items()
            if v.get("type") in ("Selector", "URLTest", "Fallback", "LoadBalance")
            and v.get("type") not in SKIP_TYPES]


def cmd_list() -> int:
    d = proxies()
    print(f"controller : {API}   secret={'<set>' if _secret() else '<missing>'}")
    for g in groups(d):
        v = d[g]
        print(f"\n[{g}]  type={v.get('type')}  now={v.get('now')}")
        opts = v.get("all") or []
        us = [o for o in opts if any(h.upper() in o.upper() for h in US_HINTS)]
        print(f"   候选 {len(opts)} 个，其中疑似美国 {len(us)} 个")
        for o in us[:10]:
            print("     -", o)
    return 0


def cmd_nodes(kw: str) -> int:
    d = proxies()
    want = kw.upper()
    seen: List[str] = []
    for g in groups(d):
        for o in (d[g].get("all") or []):
            if want in o.upper() and o not in seen:
                seen.append(o)
    print(f"名字含 {kw!r} 的节点 {len(seen)} 个:")
    for s in seen:
        print("  -", s)
    return 0 if seen else 1


def cmd_use(kw: str) -> int:
    d = proxies()
    want = kw.upper()
    # 只在「自身选项里含目标节点」的组上切，且优先 Selector
    targets = []
    for g in groups(d):
        v = d[g]
        opts = v.get("all") or []
        hit = [o for o in opts if want in o.upper()]
        if hit:
            targets.append((0 if v.get("type") == "Selector" else 1, g, hit[0]))
    if not targets:
        print(f"!! 没有任何策略组能选到含 {kw!r} 的节点")
        return 1
    targets.sort()
    for _, g, node in targets:
        r = requests.put(f"{API}/proxies/{requests.utils.quote(g)}",
                         headers=_hdr(), json={"name": node}, timeout=10)
        print(f"PUT {g:<24} -> {node:<40} HTTP {r.status_code}")
    return cmd_ip()


def cmd_ip() -> int:
    for url in ("https://ipinfo.io/json", "https://api.ipify.org?format=json"):
        try:
            j = requests.get(url, timeout=20).json()
            if "ip" in j:
                print("egress:", json.dumps(j, ensure_ascii=False))
                cc = (j.get("country") or "").upper()
                print("=> 判定:", "US ✅" if cc == "US" else f"非美国 ❌ ({cc})")
                return 0 if cc == "US" else 2
        except Exception as exc:  # noqa: BLE001
            print("ip check err:", exc)
    return 2


def main(argv: List[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "list":
        return cmd_list()
    if cmd == "nodes":
        return cmd_nodes(rest[0] if rest else "美国")
    if cmd == "use":
        return cmd_use(rest[0] if rest else "美国")
    if cmd == "ip":
        return cmd_ip()
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
