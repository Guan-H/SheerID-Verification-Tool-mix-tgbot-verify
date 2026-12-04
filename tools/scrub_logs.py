"""Scrub leaked credentials from logs on disk (Telegram bot URL tokens, bearer tokens).

Handles UTF-8, UTF-8-BOM and UTF-16LE/BE log files (PowerShell `>` redirection
writes UTF-16LE), rewriting each file back in its original encoding.

Usage: python tools/scrub_logs.py [--dry-run]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "logs"

PATTERNS = (
    (re.compile(r"(api\.telegram\.org/bot)([A-Za-z0-9:_-]{20,})"), r"\1<BOT_TOKEN>"),
    (re.compile(r"(bot)(\d{6,12}:[A-Za-z0-9_-]{25,})"), r"\1<BOT_TOKEN>"),
    (re.compile(r"(?i)(bearer\s+)([A-Za-z0-9._-]{20,})"), r"\1<REDACTED>"),
    (re.compile(r"(?i)((?:token|api[_-]?key|password|secret)=)([^\s&\"']{8,})"), r"\1<REDACTED>"),
)

TEXT_SUFFIXES = {".log", ".jsonl", ".txt", ".json", ".js", ".md"}


def read_any(raw: bytes) -> tuple[str, str]:
    """Return (text, encoding) for a log blob, sniffing the BOM."""
    if raw[:2] == b"\xff\xfe" or raw[:2] == b"\xfe\xff":
        return raw.decode("utf-16", errors="replace"), "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw.decode("utf-8-sig", errors="replace"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace"), "utf-8"


def main() -> int:
    dry = "--dry-run" in sys.argv
    to_utf8 = "--to-utf8" in sys.argv
    total_files = 0
    total_hits = 0
    for path in sorted(LOG_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            raw = path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            print(f"  skip {path.name}: {exc}")
            continue
        text, encoding = read_any(raw)
        hits = 0
        new = text
        for pattern, repl in PATTERNS:
            new, n = pattern.subn(repl, new)
            hits += n
        needs_utf8 = to_utf8 and encoding != "utf-8"
        if hits or needs_utf8:
            total_files += 1
            total_hits += hits
            out_encoding = "utf-8" if (to_utf8 or encoding != "utf-8") else encoding
            if not dry:
                path.write_bytes(new.encode(out_encoding, errors="replace"))
            action = "scrubbed" if hits else "re-encoded"
            print(f"  {'would ' + action if dry else action:<11} {path.name:<26} {hits:>5} hit(s)  "
                  f"{len(raw):,} -> {len(new.encode(out_encoding, errors='replace')):,} bytes  "
                  f"[{encoding} -> {out_encoding}]")
    print(f"-> {total_files} file(s), {total_hits} credential occurrence(s) "
          f"{'found' if dry else 'removed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
