#!/usr/bin/env python3
"""Pre-deploy checks: sitemap targets, page metadata, JSON-LD and GA4 wiring."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.re-el.co.za"
errors = []
warnings = []


def check_sitemap():
    path = ROOT / "sitemap.xml"
    text = path.read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", text)
    if not locs:
        errors.append("sitemap.xml has no URLs")
    for loc in locs:
        if not loc.startswith(SITE):
            errors.append(f"sitemap URL not on {SITE}: {loc}")
            continue
        rel = loc[len(SITE):].strip("/")
        target = ROOT / rel / "index.html" if rel else ROOT / "index.html"
        if not target.is_file():
            errors.append(f"sitemap target missing: {loc}")
        if f"<lastmod>" not in text[text.index(loc):text.index(loc) + 400]:
            warnings.append(f"sitemap entry has no lastmod: {loc}")
    print(f"sitemap: {len(locs)} URLs checked")


def check_pages():
    pages = [p for p in ROOT.rglob("*.html") if "node_modules" not in p.parts]
    for path in sorted(pages):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        for label, pattern in (
            ("title", r"<title>[^<]+</title>"),
            ("description", r'<meta name="description"'),
            ("canonical", r'<link rel="canonical"'),
            ("h1", r"<h1[\s>]"),
        ):
            if not re.search(pattern, text):
                errors.append(f"{rel}: missing {label}")

        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        if not blocks:
            errors.append(f"{rel}: no JSON-LD")
            continue
        dated = False
        for block in blocks:
            try:
                data = json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD ({exc.msg})")
                continue
            graph = data.get("@graph", [data])
            if any("dateModified" in node for node in graph):
                dated = True
        if not dated:
            errors.append(f"{rel}: no dateModified in JSON-LD")
    print(f"pages: {len(pages)} HTML files checked")


def check_local():
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    if "ChIJGewHGuZDoSIRIAemzCgvq78" not in home:
        errors.append("Google Business Profile place ID missing from homepage schema")
    if "g.page/r/CSAHpswoL6u_EBM/review" not in home:
        errors.append("Google review link missing from homepage footer")
    if "LocalBusiness" not in home:
        errors.append("LocalBusiness type missing from homepage schema")


def check_analytics():
    path = ROOT / "assets" / "js" / "analytics.js"
    if not path.is_file():
        errors.append("assets/js/analytics.js missing - run npm run build")
        return
    text = path.read_text(encoding="utf-8")
    if "__GA4_MEASUREMENT_ID__" in text:
        errors.append("GA4 build token was not substituted - run npm run build")
    elif not re.search(r'ga4MeasurementId: "G-[A-Z0-9]{8,}"', text):
        warnings.append("GA4 is off (set GA4_MEASUREMENT_ID and rebuild to enable)")
    if "ReELTrack" not in text:
        errors.append("analytics.js has no ReELTrack API")


def main():
    check_sitemap()
    check_pages()
    check_local()
    check_analytics()
    for message in warnings:
        print(f"WARN  {message}")
    for message in errors:
        print(f"FAIL  {message}")
    if errors:
        raise SystemExit(f"{len(errors)} error(s) - fix before deploying")
    print("OK: ready to deploy")


if __name__ == "__main__":
    main()
