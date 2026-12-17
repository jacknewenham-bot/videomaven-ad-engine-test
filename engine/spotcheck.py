"""Spot-check AI video labels on a random sample, instead of checking every one.

1. sample(): pick a random sample of labeled clips and write a sheet with a blank
   'correct' column (yes or no) for the ads expert.
2. score(): read the filled sheet and report label accuracy.

Below the accuracy bar, labeling needs work before you scale it up: fix the
labeling prompt or examples, re-label, and spot-check again.
STATUS: labeling quality is still being tuned. Until it clears the bar on two
runs in a row, treat AI labels as drafts.
"""

import csv
import math
import random
from pathlib import Path

ACCURACY_BAR = 0.9
DEFAULT_SHARE = 0.2
MIN_SAMPLE = 10


def sample(labels_csv, out_csv, n: int = 0, seed: int = 0) -> list:
    with Path(labels_csv).open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("No labeled clips to sample.")
    size = n or max(MIN_SAMPLE, math.ceil(len(rows) * DEFAULT_SHARE))
    size = min(size, len(rows))
    picked = random.Random(seed or None).sample(rows, size)
    fields = list(rows[0].keys()) + ["correct", "fix"]
    with Path(out_csv).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in picked:
            w.writerow(dict(r, correct="", fix=""))
    return picked


def score(sheet_csv) -> dict:
    with Path(sheet_csv).open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    checked = [r for r in rows if str(r.get("correct", "")).strip()]
    right = sum(1 for r in checked if str(r["correct"]).strip().lower() in ("yes", "y", "1", "true"))
    accuracy = right / len(checked) if checked else 0.0
    return {
        "checked": len(checked),
        "unchecked": len(rows) - len(checked),
        "correct": right,
        "accuracy": round(accuracy, 3),
        "passes": bool(checked) and accuracy >= ACCURACY_BAR,
        "fixes": [r for r in checked if str(r["correct"]).strip().lower() not in ("yes", "y", "1", "true")],
    }


def verdict(result: dict) -> str:
    if not result["checked"]:
        return "Nothing checked yet. Fill in the 'correct' column."
    pct = f"{result['accuracy'] * 100:.0f}%"
    if result["passes"]:
        return f"{pct} of sampled labels correct ({result['correct']} of {result['checked']}). Labels are good enough to use."
    return (f"{pct} of sampled labels correct ({result['correct']} of {result['checked']}), below the {ACCURACY_BAR * 100:.0f}% bar. "
            "Labeling needs work before you scale: fix the labeling prompt, re-label, and spot-check again.")
