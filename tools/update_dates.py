#!/usr/bin/env python3
"""Keep structured-data and sitemap dates honest at build time.

Usage:
    python3 tools/update_dates.py [YYYY-MM-DD]

The stamp represents the build being published, so dates never run ahead of
what is actually live. Individual article publish dates are left untouched.
"""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()

if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", STAMP):
    raise SystemExit("date must be YYYY-MM-DD")


def update_html(path):
    text = path.read_text(encoding="utf-8")
    updated = re.sub(
        r'("dateModified"\s*:\s*")[^"]*(")',
        lambda m: m.group(1) + STAMP + m.group(2),
        text,
    )
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def update_sitemap():
    path = ROOT / "sitemap.xml"
    text = path.read_text(encoding="utf-8")
    updated = re.sub(
        r"(<lastmod>)[^<]*(</lastmod>)",
        lambda m: m.group(1) + STAMP + m.group(2),
        text,
    )
    if updated != text:
        path.write_text(updated, encoding="utf-8")


def main():
    changed = 0
    for path in sorted(ROOT.rglob("*.html")):
        if "node_modules" in path.parts:
            continue
        if update_html(path):
            changed += 1
    update_sitemap()
    print(f"dates: {STAMP} ({changed} HTML files updated)")


if __name__ == "__main__":
    main()
