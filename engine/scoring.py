"""Rank angles by value, evidence, and buying readiness.

Each angle row needs: id, avatar, awareness, value (1 to 5), confidence (0 to 1),
demand (0 to 100), buyer_mentions (how many interviews or calls raised it), and
complaint_match (1 if it answers a ranked competitor complaint, else 0), and
optionally prior (how many ads the brand already ran on this same angle).

The formula favors angles that buyers raised themselves. Search demand helps,
but it can't carry an angle on its own.
"""

import csv
from pathlib import Path

# Direct response works best with people who know they have the problem.
AWARENESS_WEIGHT = {
    "unaware": 0.3,
    "problem": 1.0,
    "solution": 1.0,
    "product": 0.8,
    "most": 0.6,
}


def score_angle(row: dict) -> float:
    value = float(row["value"])
    confidence = float(row["confidence"])
    demand = float(row.get("demand") or 0)
    mentions = int(row.get("buyer_mentions") or 0)
    complaint = int(row.get("complaint_match") or 0)
    awareness = row["awareness"].strip().lower()
    if not 1 <= value <= 5:
        raise ValueError(f"{row.get('id')}: value must be 1 to 5")
    if not 0 <= confidence <= 1:
        raise ValueError(f"{row.get('id')}: confidence must be 0 to 1")
    if awareness not in AWARENESS_WEIGHT:
        raise ValueError(f"{row.get('id')}: awareness must be one of {', '.join(AWARENESS_WEIGHT)}")

    base = 100 * (value / 5) * confidence
    demand_factor = 0.6 + 0.4 * min(max(demand, 0), 100) / 100
    evidence_factor = 1 + 0.08 * min(mentions, 5) + 0.1 * complaint
    prior = int(row.get("prior") or 0)
    return round(base * demand_factor * evidence_factor * AWARENESS_WEIGHT[awareness] / (1 + prior), 1)


def rank(rows: list) -> list:
    scored = [dict(r, score=score_angle(r)) for r in rows]
    return sorted(scored, key=lambda r: r["score"], reverse=True)


def rank_file(path) -> list:
    with Path(path).open(newline="") as f:
        return rank(list(csv.DictReader(f)))
