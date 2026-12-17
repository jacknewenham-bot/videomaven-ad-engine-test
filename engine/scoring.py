"""Rank angles. The weights are spelled out below. STATUS: in progress (draft numbers, not yet tuned on results).

Each angle row needs: id, avatar, awareness, value (1 to 5), confidence (0 to 1),
demand (0 to 100), buyer_mentions (how many interviews or calls raised it), and
complaint_match (1 if it answers a ranked competitor complaint, else 0).
Optional: prior (how many ads the brand already ran on this same angle).

How the score is built (out of 100 before multipliers):

  Buyer evidence   up to 50 points   10 points per interview or call that raised it, capped at 5
  Complaint match        25 points   it answers a ranked competitor complaint
  Search demand    up to 25 points   demand x 0.25, but ONLY if buyer evidence clears the bar
                                     (at least 2 buyer mentions). Demand can raise a score;
                                     it can't carry an angle on its own.

Then multiplied by:
  value / 5 (from checkpoint 1) x confidence x awareness weight, and divided by (1 + prior).
"""

import csv
from pathlib import Path

STATUS = "in progress"

WEIGHTS = {
    "buyer_points_per_mention": 10,
    "buyer_mention_cap": 5,
    "complaint_points": 25,
    "demand_max_points": 25,
    "demand_needs_buyer_mentions": 2,
}

# Direct response works best with people who know they have the problem.
AWARENESS_WEIGHT = {
    "unaware": 0.3,
    "problem": 1.0,
    "solution": 1.0,
    "product": 0.8,
    "most": 0.6,
}


def explain(row: dict) -> dict:
    value = float(row["value"])
    confidence = float(row["confidence"])
    demand = min(max(float(row.get("demand") or 0), 0), 100)
    mentions = int(row.get("buyer_mentions") or 0)
    complaint = int(row.get("complaint_match") or 0)
    prior = int(row.get("prior") or 0)
    awareness = row["awareness"].strip().lower()
    if not 1 <= value <= 5:
        raise ValueError(f"{row.get('id')}: value must be 1 to 5")
    if not 0 <= confidence <= 1:
        raise ValueError(f"{row.get('id')}: confidence must be 0 to 1")
    if awareness not in AWARENESS_WEIGHT:
        raise ValueError(f"{row.get('id')}: awareness must be one of {', '.join(AWARENESS_WEIGHT)}")

    w = WEIGHTS
    buyer = w["buyer_points_per_mention"] * min(mentions, w["buyer_mention_cap"])
    complaint_pts = w["complaint_points"] if complaint else 0
    demand_counts = mentions >= w["demand_needs_buyer_mentions"]
    demand_pts = w["demand_max_points"] * demand / 100 if demand_counts else 0
    points = buyer + complaint_pts + demand_pts
    multiplier = (value / 5) * confidence * AWARENESS_WEIGHT[awareness] / (1 + prior)
    return {
        "buyer": buyer,
        "complaint": complaint_pts,
        "demand": round(demand_pts, 1),
        "demand_counted": demand_counts,
        "points": round(points, 1),
        "multiplier": round(multiplier, 3),
        "score": round(points * multiplier, 1),
    }


def score_angle(row: dict) -> float:
    return explain(row)["score"]


def rank(rows: list) -> list:
    scored = [dict(r, score=score_angle(r)) for r in rows]
    return sorted(scored, key=lambda r: r["score"], reverse=True)


def rank_file(path) -> list:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return rank(list(csv.DictReader(f)))
