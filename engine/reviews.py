"""Group competitors' negative reviews into themes that can become hooks.

Input CSV columns: competitor, source, rating, date, url, text.
Only reviews rated 3 or lower are used. Themes are matched by keywords, so a
person should read the samples before trusting the counts (checkpoint 2).
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

THEMES = {
    "looks or sounds AI": ["ai", "robotic", "fake", "generic", "avatar", "voiceover", "voice over"],
    "slow turnaround": ["slow", "late", "delay", "waited", "deadline", "took forever"],
    "poor quality": ["quality", "blurry", "low quality", "amateur", "bad edit", "sloppy"],
    "creators unreliable": ["creator", "ghosted", "no-show", "didn't deliver", "never delivered", "flaky"],
    "hidden costs": ["hidden", "extra fee", "charged", "expensive", "overpriced", "price"],
    "no results": ["no sales", "didn't convert", "no results", "roas", "waste", "wasted"],
    "revisions and support": ["revision", "support", "refund", "response", "communication", "ignored"],
}


def load(path) -> list:
    with Path(path).open(newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        try:
            rating = float(r.get("rating") or 0)
        except ValueError:
            continue
        if 0 < rating <= 3 and (r.get("text") or "").strip():
            out.append(r)
    return out


def themes(reviews: list, samples: int = 3, theme_map: dict = None) -> list:
    """theme_map overrides THEMES: {"theme name": ["keyword", ...]}, for any category."""
    theme_map = theme_map or THEMES
    buckets = defaultdict(list)
    for r in reviews:
        text = r["text"].lower()
        matched = [t for t, words in theme_map.items() if any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in words)]
        for t in matched or ["other"]:
            buckets[t].append(r)
    result = []
    for theme, items in buckets.items():
        competitors = sorted({i.get("competitor", "") for i in items})
        result.append({
            "theme": theme,
            "count": len(items),
            "competitors": competitors,
            "samples": [i["text"].strip()[:240] for i in items[:samples]],
        })
    return sorted(result, key=lambda x: x["count"], reverse=True)


def to_markdown(rows: list) -> str:
    lines = ["# Competitor complaint themes", "", "Rank these at checkpoint 2. Each theme is a hook candidate.", ""]
    for r in rows:
        lines.append(f"## {r['theme']} ({r['count']} reviews; {', '.join(r['competitors'])})")
        lines.extend(f"- \"{s}\"" for s in r["samples"])
        lines.append("")
    return "\n".join(lines)
