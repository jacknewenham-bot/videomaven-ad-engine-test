"""Rank angles: audience x awareness x desire. Every factor is shown, nothing is hidden.

    ./wma score RUN            -> research/ranking.csv and visuals/scoring.html
    ./wma score angles.csv     -> print the ranking

One row per angle in RUN/research/angles.csv:

  id, niche, audience, awareness, desire, angle,
  value (1-5), confidence (0-1), desire_fit (0-1, default 1),
  google_volume (the audience's monthly searches, summed over its distinct terms),
  reddit_score (the audience's Reddit thread scores, summed, floor 0),
  advertisers (distinct advertisers verified on this angle),
  buyer_mentions (customer interviews and sales calls that raised it),
  review_mentions (reviews, Reddit posts, and comments that raised it; count at half weight),
  complaint_match (1 if it answers a ranked competitor complaint),
  prior (how many ads the brand already ran on this angle)

`avatar` works in place of `audience`, and a ready `demand` (0-100) in place of
google_volume and reddit_score.

How the score is built, in five steps:

1. Demand (0-100), per audience. Each signal is put on a log scale against the
   largest audience in the run: log(1 + total) / log(1 + largest). Then
   demand = 70 x Google + 30 x Reddit, rounded. Totals are directional; terms
   overlap, so they are never counted as unique people.
2. Opportunity = 100 x value/5 x confidence x (0.70 + 0.30 x demand/100) x competition.
   Competition is 0.94 when three or more advertisers already run it, else 1.
   Demand moves the score by at most 30%, so search volume can't carry an angle alone.
3. x awareness weight x desire fit. Problem-aware people respond best to direct response.
4. x evidence boost: 1 + 0.08 per interview or call mention + 0.04 per review or Reddit
   mention (together up to 0.40) + 0.10 for a complaint match, so at most 1.5. With no
   interviews or calls, ten reviews or posts reach the same lift as five interviews. Buyer evidence lifts an angle; its absence never sinks one. An angle
   nobody has bought on yet (found in social listening, search, or Reddit) still ranks
   on demand, value, and fit. Those are marked untapped.
5. / (1 + prior). An angle the brand already ran counts for less.

Weights are editorial assumptions, relative within a run. They don't predict revenue.
"""

import csv
import math
from pathlib import Path

STATUS = "in use; weights are editorial assumptions, tune them on results"

AWARENESS_WEIGHT = {"unaware": 0.54, "problem": 1.00, "solution": 0.95, "product": 0.62, "most": 0.36}
WEIGHTS = {
    "google_share": 70,
    "reddit_share": 30,
    "demand_floor": 0.70,           # opportunity keeps 70% with zero demand
    "demand_range": 0.30,           # demand adds up to 30%
    "competition_factor": 0.94,     # when this many advertisers or more already run it...
    "competition_at": 3,
    "boost_per_mention": 0.08,      # an interview or sales call
    "boost_per_review": 0.04,       # a review, Reddit post, or comment: half the weight
    "mention_cap": 5,
    "mention_boost_cap": 0.40,      # interviews and reviews together lift at most this much
    "complaint_boost": 0.10,
}
FACTORS = [
    ("demand", "Demand", "70% Google + 30% Reddit, log scale, per audience"),
    ("opportunity", "Opportunity", "100 x value/5 x confidence x (0.70 + 0.30 x demand) x competition"),
    ("awareness_w", "Awareness", "unaware 0.54, problem 1.00, solution 0.95, product 0.62, most 0.36"),
    ("desire_fit", "Desire fit", "0 to 1: how well the product delivers this desire"),
    ("boost", "Evidence boost", "1 + 0.08 per interview or call + 0.04 per review or Reddit post (together max 0.40) + 0.10 complaint match"),
    ("prior_div", "Repeat", "divide by 1 + ads already run on it"),
]


def _f(row, key, default=0.0):
    v = row.get(key)
    try:
        return float(v) if v not in (None, "") else default
    except ValueError:
        raise ValueError(f"{row.get('id')}: {key} must be a number, got {v!r}")


def audience(row) -> str:
    return (row.get("audience") or row.get("avatar") or "").strip()


def _norm(total: float, largest: float) -> float:
    return math.log1p(max(total, 0)) / math.log1p(largest) if largest > 0 else 0.0


def demand_by_audience(rows: list) -> dict:
    """{audience: (demand 0-100, google total, reddit total)} from the rows' audience totals."""
    g, r = {}, {}
    for row in rows:
        a = audience(row)
        if row.get("google_volume") not in (None, ""):
            g[a] = max(g.get(a, 0.0), _f(row, "google_volume"))
        if row.get("reddit_score") not in (None, ""):
            r[a] = max(r.get(a, 0.0), max(_f(row, "reddit_score"), 0.0))
    gmax, rmax = max(g.values(), default=0), max(r.values(), default=0)
    out = {}
    for a in set(g) | set(r):
        d = WEIGHTS["google_share"] * _norm(g.get(a, 0), gmax) + WEIGHTS["reddit_share"] * _norm(r.get(a, 0), rmax)
        out[a] = (int(round(d)), g.get(a, 0.0), r.get(a, 0.0))
    return out


def explain(row: dict, demand_table: dict = None) -> dict:
    """Every factor behind one angle's score."""
    rid = row.get("id", "")
    value, confidence = _f(row, "value"), _f(row, "confidence")
    desire_fit = _f(row, "desire_fit", 1.0)
    awareness = (row.get("awareness") or "").strip().lower()
    if not 1 <= value <= 5:
        raise ValueError(f"{rid}: value must be 1 to 5")
    if not 0 <= confidence <= 1:
        raise ValueError(f"{rid}: confidence must be 0 to 1")
    if not 0 <= desire_fit <= 1:
        raise ValueError(f"{rid}: desire_fit must be 0 to 1")
    if awareness not in AWARENESS_WEIGHT:
        raise ValueError(f"{rid}: awareness must be one of {', '.join(AWARENESS_WEIGHT)}")
    w = WEIGHTS
    a = audience(row)
    if demand_table and a in demand_table:
        demand, google, reddit = demand_table[a]
        demand_from = "measured"
    else:
        demand, google, reddit = int(round(min(max(_f(row, "demand"), 0), 100))), None, None
        demand_from = "given" if row.get("demand") not in (None, "") else "none"
    advertisers = int(_f(row, "advertisers"))
    competition = w["competition_factor"] if advertisers >= w["competition_at"] else 1.0
    opportunity = 100 * value / 5 * confidence * (w["demand_floor"] + w["demand_range"] * demand / 100) * competition
    aw = AWARENESS_WEIGHT[awareness]
    mentions = int(_f(row, "buyer_mentions"))
    reviews = int(_f(row, "review_mentions"))
    complaint = 1 if int(_f(row, "complaint_match")) else 0
    lift = min(w["mention_boost_cap"], w["boost_per_mention"] * min(mentions, w["mention_cap"]) + w["boost_per_review"] * reviews)
    boost = 1 + lift + w["complaint_boost"] * complaint
    prior = int(_f(row, "prior"))
    score = opportunity * aw * desire_fit * boost / (1 + prior)
    return {
        "id": rid, "niche": row.get("niche", ""), "audience": a, "awareness": awareness, "desire": row.get("desire", ""),
        "angle": row.get("angle", ""), "value": value, "confidence": confidence,
        "google_volume": google, "reddit_score": reddit, "demand": demand, "demand_from": demand_from,
        "advertisers": advertisers, "competition": competition, "opportunity": round(opportunity, 1),
        "awareness_w": aw, "desire_fit": desire_fit, "buyer_mentions": mentions, "review_mentions": reviews, "complaint_match": complaint,
        "boost": round(boost, 2), "prior": prior, "prior_div": 1 + prior,
        "untapped": mentions == 0 and reviews == 0 and prior == 0 and advertisers == 0,
        "score": round(score, 1),
    }


def rank(rows: list) -> list:
    """Rows with their factors, best first; marks each audience's strongest angle."""
    table = demand_by_audience(rows)
    out = [dict(r, **explain(r, table)) for r in rows]
    out.sort(key=lambda r: r["score"], reverse=True)
    seen = set()
    for r in out:
        r["first_for_audience"] = r["audience"] not in seen
        seen.add(r["audience"])
    return out


def score_angle(row: dict) -> float:
    return explain(row)["score"]


def read(path) -> list:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rank_file(path) -> list:
    return rank(read(path))


COLUMNS = ["rank", "id", "score", "niche", "audience", "awareness", "desire", "angle", "untapped", "first_for_audience",
           "demand", "google_volume", "reddit_score", "advertisers", "competition", "value", "confidence", "opportunity",
           "awareness_w", "desire_fit", "buyer_mentions", "review_mentions", "complaint_match", "boost", "prior"]


def write_csv(ranked: list, out) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        wr.writeheader()
        for i, r in enumerate(ranked, start=1):
            wr.writerow(dict(r, rank=i, untapped="yes" if r["untapped"] else "", first_for_audience="yes" if r["first_for_audience"] else "",
                             google_volume="" if r["google_volume"] is None else int(r["google_volume"]),
                             reddit_score="" if r["reddit_score"] is None else int(r["reddit_score"])))
    return out


def _evidence(r: dict) -> str:
    bits = []
    if r.get("buyer_mentions"):
        bits.append(f"{r['buyer_mentions']} interview or call mention{'s' if r['buyer_mentions'] != 1 else ''}")
    if r.get("review_mentions"):
        bits.append(f"{r['review_mentions']} review or Reddit mention{'s' if r['review_mentions'] != 1 else ''}")
    if r.get("complaint_match"):
        bits.append("complaint match")
    return ", ".join(bits) or "no buyer evidence yet"


def line(r: dict) -> str:
    """One angle's working, as text, for the chat."""
    d = f"demand {r['demand']}" + (f" (Google {int(r['google_volume'])}, Reddit {int(r['reddit_score'])})" if r["demand_from"] == "measured" else "")
    comp = f" x competition {r['competition']}" if r["competition"] != 1 else ""
    return (f"100 x {r['value']:g}/5 x conf {r['confidence']:g} x (0.70 + 0.30 x {d}){comp} = {r['opportunity']}; "
            f"x awareness {r['awareness_w']} x desire fit {r['desire_fit']:g} x boost {r['boost']} "
            f"({_evidence(r)})"
            f"{f' / {r['prior_div']} (ran before)' if r['prior'] else ''} = {r['score']}")


OVER_100 = ("Scores aren't out of 100. The base opportunity tops out at 100, then buyer evidence can multiply it by up to 1.5, "
            "so a strong angle can pass 100. Compare angles with each other, not with 100.")


def rank_visual(ranked: list) -> dict:
    """The rank stage's page data, built from the real scores, so the page always matches the formula."""
    top = ranked[:6]
    head = (f"\u201c{ranked[0]['angle']}\u201d ranks first at {ranked[0]['score']:g}: {ranked[0]['audience'].lower()}, {ranked[0]['awareness']} aware."
            if ranked else "No angles yet.")
    over = [r for r in ranked if r["score"] > 100]
    return {
        "headline": head,
        "flow": [
            {"label": "Went in", "items": [f"{len(ranked)} angles", "Google and Reddit demand per buyer group", "Interview, call, review, and Reddit mentions, and complaint matches"]},
            {"label": "What happened", "items": ["Opportunity = 100 x value/5 x confidence x (0.70 + 0.30 x demand/100), 6% off with 3 or more advertisers",
                                                 "Times awareness weight and desire fit", "Times an evidence boost of up to 1.5x, divided by 1 + times it ran before"]},
            {"label": "Came out", "items": ["research/ranking.csv", "The opportunity matrix"]},
        ],
        "chart": {"title": "Angle scores", "unit": "", "bars": [
            {"label": f"{r['id']} \u00b7 {r['angle']}", "value": r["score"], "highlight": i < 3} for i, r in enumerate(top)]},
        "choices": [{"choice": f"{r['id']}: {r['angle']} ({r['score']:g})", "why": line(r), "by": "Claude"} for r in ranked[:3]],
        "table": {"title": "Why some scores pass 100" if over else "How to read the scores", "columns": ["Note"], "rows": [[OVER_100]]},
        "next": "The concept matrix builds concepts from the top angles. The opportunity matrix shows where each angle sits.",
    }
