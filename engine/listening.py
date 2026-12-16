"""Open social listening: which groups of people show up around the problem?

No ICP filter. Search Reddit and Google around the problem itself, then label each
post or page with the group the person belongs to (their own words for who they are).
Input CSV: id, source, url, text, group, phrase
  group   who the person is, e.g. "solo skincare founder", "agency owner"
  phrase  their words for the problem, quoted

The report lists every group by how often it shows up, and flags groups that aren't
in the known list (from kickoff), so ICPs nobody has tried yet can surface.
"""

import csv
from collections import defaultdict
from pathlib import Path


def load(path) -> list:
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if (r.get("group") or "").strip()]


def groups(rows: list, known=(), samples: int = 3) -> list:
    known_l = [k.strip().lower() for k in known if k.strip()]
    buckets = defaultdict(list)
    for r in rows:
        buckets[r["group"].strip().lower()].append(r)
    out = []
    for g, items in buckets.items():
        is_known = any(k in g or g in k for k in known_l)
        out.append({
            "group": g,
            "count": len(items),
            "sources": sorted({i.get("source", "") for i in items}),
            "known": is_known,
            "phrases": [i.get("phrase") or i.get("text", "")[:160] for i in items[:samples]],
        })
    return sorted(out, key=lambda x: (-x["count"], x["group"]))


def to_markdown(rows: list) -> str:
    new = [r for r in rows if not r["known"]]
    lines = [
        "# Open social listening",
        "",
        f"{sum(r['count'] for r in rows)} posts and pages, {len(rows)} groups of people. {len(new)} groups aren't in the known list.",
        "",
        "| Group | Mentions | Known ICP? | Sources | In their words |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        quote = "; ".join(f'"{p}"' for p in r["phrases"][:2]).replace("|", "/")
        lines.append(f"| {r['group']} | {r['count']} | {'yes' if r['known'] else 'NEW'} | {', '.join(r['sources'])} | {quote} |")
    if new:
        lines += ["", "## New groups worth a look", ""] + [f"- {r['group']} ({r['count']} mentions)" for r in new]
    return "\n".join(lines) + "\n"
