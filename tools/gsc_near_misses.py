#!/usr/bin/env python3
"""Turn a Google Search Console Performance CSV into a prioritised action list.

Export from GSC: Performance -> Queries -> Download CSV. A 3-month range works
best. The Pages-tab export works too; the script detects which one it got.

Usage:
    python3 tools/gsc_near_misses.py gsc-queries.csv
    python3 tools/gsc_near_misses.py gsc-queries.csv --min 5 --max 20 \
        --out reports/near-misses.md

Ranking uses impressions multiplied by the CTR gap to position 3. It is a way
to choose what to work on first, not a traffic forecast.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

# Indicative blended CTR by position, used only for relative ranking.
CTR = {1: .284, 2: .153, 3: .110, 4: .081, 5: .063, 6: .051,
       7: .041, 8: .036, 9: .030, 10: .026}


def est_ctr(pos):
    if pos <= 10:
        return CTR.get(max(1, int(round(pos))), .026)
    return max(.008, .022 - (pos - 11) * .0012)


def norm(value):
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def number(value):
    value = re.sub(r"[^\d.\-]", "", (value or "").replace(",", ""))
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def find_col(header, *needles):
    for index, name in enumerate(header):
        if all(word in name for word in needles):
            return index
    return None


def load(path):
    raw = path.read_bytes().decode("utf-8-sig", errors="replace")
    rows = [r for r in csv.reader(raw.splitlines()) if any(c.strip() for c in r)]

    header_index = None
    for index, row in enumerate(rows[:10]):
        if any("position" in norm(cell) for cell in row):
            header_index = index
            break
    if header_index is None:
        raise SystemExit("No header row containing 'Position' was found.")

    header = [norm(cell) for cell in rows[header_index]]
    query_col = find_col(header, "quer")
    if query_col is None:
        query_col = find_col(header, "keyword")
    page_col = find_col(header, "page")
    if page_col is None:
        page_col = find_col(header, "url")
    clicks_col = find_col(header, "click")
    impr_col = find_col(header, "impression")
    pos_col = find_col(header, "position")

    label_col = query_col if query_col is not None else page_col
    if label_col is None:
        raise SystemExit("CSV has neither a Query nor a Page column.")
    if pos_col is None:
        raise SystemExit("CSV has no Position column.")

    label_name = "Query" if query_col is not None else "Page"
    parsed = []
    for row in rows[header_index + 1:]:
        def cell(col):
            return row[col].strip() if col is not None and col < len(row) else ""

        label = cell(label_col)
        position = number(cell(pos_col))
        if not label or position is None:
            continue
        parsed.append({
            "label": label,
            "page": cell(page_col),
            "clicks": number(cell(clicks_col)) or 0,
            "impressions": number(cell(impr_col)) or 0,
            "position": position,
        })
    return label_name, parsed


def table(rows, label_name, has_page):
    if has_page:
        head = [f"| {label_name} | Page | Clicks | Impr. | Pos. | Opp. |",
                "|---|---|---:|---:|---:|---:|"]
    else:
        head = [f"| {label_name} | Clicks | Impr. | Pos. | Opp. |",
                "|---|---:|---:|---:|---:|"]

    body = []
    for row in rows:
        label = row["label"].replace("|", "\\|")
        cells = [f"| {label} "]
        if has_page:
            page = row["page"].replace("|", "\\|") or "(unknown)"
            cells.append(f"| {page} ")
        cells += [f"| {row['clicks']:.0f} ", f"| {row['impressions']:.0f} ",
                  f"| {row['position']:.1f} ", f"| {row['score']:.0f} |"]
        body.append("".join(cells))
    return head + body


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path, help="GSC Performance CSV export")
    parser.add_argument("--min", type=float, default=5, help="lowest position to include (default 5)")
    parser.add_argument("--max", type=float, default=20, help="highest position to include (default 20)")
    parser.add_argument("--out", type=Path, help="also write the report to this file")
    args = parser.parse_args()

    if not args.csv.exists():
        raise SystemExit(f"CSV not found: {args.csv}")

    label_name, rows = load(args.csv)
    near = [r for r in rows if args.min <= r["position"] <= args.max]
    for row in near:
        gain = max(.004, est_ctr(3) - est_ctr(row["position"]))
        row["score"] = row["impressions"] * gain
    near.sort(key=lambda r: (-r["score"], r["position"]))

    has_page = any(r["page"] for r in near)
    quick = [r for r in near if r["position"] <= 10]
    longer = [r for r in near if r["position"] > 10]

    out = [
        "# Search Console near misses",
        "",
        f"Source: `{args.csv.name}` · positions {args.min:g}-{args.max:g} · "
        f"{len(near)} of {len(rows)} rows qualify.",
        "",
        "Opportunity = impressions x CTR gap to position 3. Use it to pick what "
        "to optimise first; it is not a traffic forecast.",
        "",
    ]
    if not near:
        out.append(f"No rows between positions {args.min:g} and {args.max:g}. "
                   "Try widening the range or a longer date window in GSC.")
    else:
        out += [f"## Quick wins - positions {args.min:g}-10", ""]
        out += table(quick, label_name, has_page) + [""]
        if longer:
            out += [f"## Build on these - positions 11-{args.max:g}", ""]
            out += table(longer, label_name, has_page) + [""]

        if has_page:
            pages = {}
            for row in near:
                page = row["page"] or "(unknown)"
                entry = pages.setdefault(page, {"n": 0, "impr": 0.0})
                entry["n"] += 1
                entry["impr"] += row["impressions"]
            out += ["## Where to work first", "",
                    "| Page | Near misses | Impressions |", "|---|---:|---:|"]
            for page, data in sorted(pages.items(), key=lambda x: -x[1]["impr"])[:15]:
                out.append(f"| {page} | {data['n']} | {data['impr']:.0f} |")
            out.append("")

    report = "\n".join(out)
    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report + "\n", encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
