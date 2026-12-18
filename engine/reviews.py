"""Group reviews into themes that can become hooks.

Two uses:
  - Competitors' negative reviews (rated 3 or lower): where they lose.
  - The brand's own positive reviews (rated 4 or higher): where it wins, and
    the exact words happy customers use.

Input CSV columns: competitor, source, rating, date, url, text.
(For the brand's own reviews, put the brand's name in the competitor column.)
Themes are matched by whole keywords, so a person should read the samples
before trusting the counts (checkpoint 2).
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

# Example themes for a video-ad agency. Every run writes its own research/complaint-themes.json for its category;
# these only apply when there isn't one, and the output says so.
THEMES = {
    "looks or sounds AI": ["ai-generated", "ai generated", "robotic", "fake", "generic", "avatar", "voiceover", "voice over"],
    "slow turnaround": ["slow", "late", "delay", "waited", "deadline", "took forever"],
    "poor quality": ["quality", "blurry", "low quality", "amateur", "bad edit", "sloppy"],
    "creators unreliable": ["creator", "ghosted", "no-show", "didn't deliver", "never delivered", "flaky"],
    "hidden costs": ["hidden", "extra fee", "charged", "expensive", "overpriced", "price"],
    "no results": ["no sales", "didn't convert", "no results", "roas", "waste", "wasted"],
    "revisions and support": ["revision", "support", "refund", "response", "communication", "ignored"],
}


WIN_THEMES = {
    "fast turnaround": ["fast", "quick", "quickly", "on time", "same day", "next day", "within a day"],
    "quality": ["quality", "professional", "polished", "beautiful", "great work", "well done", "high quality"],
    "results": ["sales", "results", "converted", "roas", "leads", "revenue", "paid off", "worth it"],
    "easy to work with": ["easy", "simple", "smooth", "hassle", "responsive", "helpful", "communication"],
    "feels real": ["real", "authentic", "natural", "genuine", "human"],
    "value": ["value", "affordable", "price", "cheaper", "worth"],
    "trust and care": ["trust", "care", "listened", "understood", "personal"],
}


def load(path, positive: bool = False) -> list:
    with Path(path).open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        try:
            rating = float(r.get("rating") or 0)
        except ValueError:
            continue
        keep = rating >= 4 if positive else 0 < rating <= 3
        if keep and (r.get("text") or "").strip():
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


def to_markdown(rows: list, positive: bool = False) -> str:
    if positive:
        lines = ["# Where we win", "", "Themes from our own four- and five-star reviews. Use customers' exact words in hooks and ad copy.", ""]
    else:
        lines = ["# Where competitors lose", "", "Themes from competitors' one- to three-star reviews. Rank these at checkpoint 2. Each theme is a hook candidate.", ""]
    for r in rows:
        lines.append(f"## {r['theme']} ({r['count']} reviews; {', '.join(r['competitors'])})")
        lines.extend(f"- \"{s}\"" for s in r["samples"])
        lines.append("")
    return "\n".join(lines)
