"""Keep only the competitor ads that fit the ICP and niche.

The broad Ad Library search returns many ads. Gemini labels each one (see
templates/ad-fit-prompt.md) and the labels go in a CSV:

  id, advertiser, source, url, text, fit_icp, fit_niche, reason

fit_icp and fit_niche are yes or no. An ad is kept only if both are yes.
Ads from the named competitors are marked, but get no free pass: they must fit too.
"""

import csv
from pathlib import Path

YES = {"yes", "y", "true", "1"}


def load(path) -> list:
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sort(ads: list, named=()) -> dict:
    named_l = {n.strip().lower() for n in named if n.strip()}
    kept, dropped, unlabeled = [], [], []
    for a in ads:
        icp = str(a.get("fit_icp", "")).strip().lower()
        niche = str(a.get("fit_niche", "")).strip().lower()
        a = dict(a, named=str(a.get("advertiser", "")).strip().lower() in named_l)
        if not icp or not niche:
            unlabeled.append(a)
        elif icp in YES and niche in YES:
            kept.append(a)
        else:
            dropped.append(a)
    return {"kept": kept, "dropped": dropped, "unlabeled": unlabeled, "total": len(ads),
            "named_kept": sum(1 for a in kept if a["named"]), "advertisers": len({a.get("advertiser", "") for a in kept})}


def to_markdown(result: dict) -> str:
    lines = [
        "# Competitor ads that fit",
        "",
        f"{result['total']} ads from the broad search. {len(result['kept'])} fit the ICP and niche, from {result['advertisers']} advertisers "
        f"({result['named_kept']} from named competitors). {len(result['dropped'])} dropped. {len(result['unlabeled'])} still need labels.",
        "",
        "| Ad | Advertiser | Named competitor | Why it fits | Link |",
        "| --- | --- | --- | --- | --- |",
    ]
    for a in result["kept"]:
        lines.append(f"| {a.get('id', '')} | {a.get('advertiser', '')} | {'yes' if a['named'] else ''} | {str(a.get('reason', '')).replace('|', '/')} | {a.get('url', '')} |")
    if result["unlabeled"]:
        lines += ["", "Label these before checkpoint 2: " + ", ".join(a.get("id", "?") for a in result["unlabeled"])]
    return "\n".join(lines) + "\n"
