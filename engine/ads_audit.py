"""Audit a brand's own Meta ads from an Ads Manager export (ad level).

Works with the standard export column names and close variants. Computes, per ad:
  hook rate  = 3-second video plays / impressions
  hold rate  = ThruPlays / 3-second video plays
  CTR, cost per result, and spend share
Then flags winners and losers against the account's own medians, among ads
with enough spend to judge.
"""

import csv
import re
import statistics
from pathlib import Path

ALIASES = {
    "ad_id": ["ad id"],
    "ad_name": ["ad name"],
    "campaign": ["campaign name"],
    "spend": ["amount spent", "spend"],
    "impressions": ["impressions"],
    "clicks": ["link clicks", "clicks (all)", "clicks"],
    "ctr": ["ctr (link click-through rate)", "ctr"],
    "results": ["results", "leads", "purchases"],
    "cost_per_result": ["cost per result", "cost per lead", "cost per purchase"],
    "plays_3s": ["3-second video plays", "3 second video plays", "video plays (3s)"],
    "thruplays": ["thruplays", "thru plays"],
    "p100": ["video plays at 100%"],
    "avg_play": ["video average play time", "average play time"],
}


def _num(v):
    if v is None:
        return None
    s = re.sub(r"[^\d.\-]", "", str(v).replace(",", ""))  # RM1,234.50, $1,234, \u20ac12, 4.2% all read as numbers
    if s in ("", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _map_columns(header: list) -> dict:
    lowered = {h: h.strip().lower() for h in header}
    found = {}
    for key, names in ALIASES.items():
        for h, low in lowered.items():
            if any(low == n or low.startswith(n + " (") or low.startswith(n) and key in ("spend",) for n in names):
                found[key] = h
                break
    return found


CODES = {"MYR": "RM", "USD": "$", "SGD": "S$", "AUD": "A$", "CAD": "C$", "GBP": "\u00a3", "EUR": "\u20ac", "IDR": "Rp", "INR": "\u20b9", "JPY": "\u00a5",
         "THB": "\u0e3f", "PHP": "\u20b1", "HKD": "HK$", "NZD": "NZ$"}


def _symbol(code: str) -> str:
    c = str(code or "").strip().upper()
    sym = CODES.get(c, c)
    return sym if sym in ("$", "\u00a3", "\u20ac", "\u00a5", "\u20b9", "\u0e3f", "\u20b1") else (sym + " " if sym else "")


def _header_currency(header: list) -> str:
    """Meta puts the account currency in the spend column's name: 'Amount spent (MYR)'."""
    for h in header:
        m = re.search(r"\(([A-Z]{3})\)", str(h))
        if m and "spent" in str(h).lower() or (m and "cost" in str(h).lower()):
            return m.group(1)
    return ""


def load(path) -> list:
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = _map_columns(reader.fieldnames or [])
        head_cur = _header_currency(reader.fieldnames or [])
        cur_col = next((h for h in (reader.fieldnames or []) if h.strip().lower() in ("currency", "account currency")), None)
        rows = []
        for r in reader:
            row = {k: r.get(h) for k, h in cols.items()}
            row["currency"] = (r.get(cur_col) if cur_col else "") or head_cur
            if not (row.get("ad_name") or row.get("ad_id")):
                continue
            rows.append(row)
    return rows


def _ratio(a, b):
    return round(a / b, 4) if a is not None and b else None


def metrics(rows: list) -> list:
    out = []
    total_spend = sum(_num(r.get("spend")) or 0 for r in rows) or 1
    for r in rows:
        spend = _num(r.get("spend")) or 0
        imps = _num(r.get("impressions"))
        plays = _num(r.get("plays_3s"))
        thru = _num(r.get("thruplays"))
        results = _num(r.get("results"))
        cpr = _num(r.get("cost_per_result"))
        if cpr is None and results:
            cpr = round(spend / results, 2)
        ctr = _num(r.get("ctr"))
        if ctr is None:
            ctr = _ratio(_num(r.get("clicks")), imps)
            ctr = round(ctr * 100, 2) if ctr is not None else None
        out.append({
            "ad_id": r.get("ad_id") or "",
            "ad_name": r.get("ad_name") or "",
            "campaign": r.get("campaign") or "",
            "spend": round(spend, 2),
            "spend_share": round(spend / total_spend, 3),
            "results": results,
            "cost_per_result": cpr,
            "ctr": ctr,
            "hook_rate": _ratio(plays, imps),
            "hold_rate": _ratio(thru, plays),
            "is_video": plays is not None and plays > 0,
        })
    return out


def currency(rows: list) -> str:
    """The currency the export is in: a Currency column or the spend column's name first, then symbols in the cells. $ if nothing says."""
    for r in rows[:50]:
        code = str(r.get("currency") or "").strip()
        if code:
            return _symbol(code)
        for k, v in r.items():
            if "currency" in str(k).lower() and str(v).strip():
                return _symbol(str(v))
            m = re.search(r"\(([A-Z]{3})\)", str(k))
            if m:
                return _symbol(m.group(1))
            m = re.match(r"\s*(RM|S\$|A\$|C\$|US\$|HK\$|\$|\u00a3|\u20ac|\u00a5|\u20b9|Rp)", str(v))
            if m:
                return m.group(1) + ("" if m.group(1) in ("$", "\u00a3", "\u20ac", "\u00a5", "\u20b9") else " ")
    return "$"


def audit(rows: list, min_spend: float = 50.0) -> dict:
    ads = metrics(rows)
    judged = [a for a in ads if a["spend"] >= min_spend]

    def med(key):
        vals = [a[key] for a in judged if a[key] is not None]
        return round(statistics.median(vals), 4) if vals else None

    medians = {k: med(k) for k in ("cost_per_result", "ctr", "hook_rate", "hold_rate")}
    for a in ads:
        flags = []
        if a["spend"] < min_spend:
            a["verdict"] = "too little spend"
            a["flags"] = flags
            continue
        cpr, m = a["cost_per_result"], medians["cost_per_result"]
        if cpr is not None and m:
            flags.append("cheap results" if cpr <= 0.8 * m else "expensive results" if cpr >= 1.25 * m else "")
        if a["hook_rate"] is not None and medians["hook_rate"]:
            flags.append("strong hook" if a["hook_rate"] >= 1.2 * medians["hook_rate"] else "weak hook" if a["hook_rate"] <= 0.8 * medians["hook_rate"] else "")
        if a["hold_rate"] is not None and medians["hold_rate"]:
            flags.append("holds attention" if a["hold_rate"] >= 1.2 * medians["hold_rate"] else "loses viewers" if a["hold_rate"] <= 0.8 * medians["hold_rate"] else "")
        a["flags"] = [f for f in flags if f]
        if "cheap results" in a["flags"]:
            a["verdict"] = "winner"
        elif "expensive results" in a["flags"]:
            a["verdict"] = "loser"
        else:
            a["verdict"] = "average"
    winners = sorted([a for a in ads if a["verdict"] == "winner"], key=lambda a: a["cost_per_result"] or 0)
    losers = sorted([a for a in ads if a["verdict"] == "loser"], key=lambda a: -(a["cost_per_result"] or 0))
    return {
        "ads": ads,
        "judged": len(judged),
        "total": len(ads),
        "total_spend": round(sum(a["spend"] for a in ads), 2),
        "video_share": round(sum(1 for a in ads if a["is_video"]) / len(ads), 2) if ads else 0,
        "medians": medians,
        "winners": winners,
        "losers": losers,
        "min_spend": min_spend, "cur": currency(rows),
    }


def _pct(v):
    return f"{v * 100:.1f}%" if v is not None else "n/a"


def to_markdown(result: dict) -> str:
    m = result["medians"]
    lines = [
        "# Own ads audit",
        "",
        f"{result['total']} ads, {result['judged']} with at least {result['cur']}{result['min_spend']:.0f} spend. Total spend {result['cur']}{result['total_spend']:,.2f}. {result['video_share'] * 100:.0f}% video.",
        "",
        f"Account medians: cost per result {m['cost_per_result']}, CTR {m['ctr']}%, hook rate {_pct(m['hook_rate'])}, hold rate {_pct(m['hold_rate'])}.",
        "",
        "| Verdict | Ad | Spend | Cost per result | CTR | Hook rate | Hold rate | Flags |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    order = {"winner": 0, "average": 1, "loser": 2, "too little spend": 3}
    for a in sorted(result["ads"], key=lambda a: (order[a["verdict"]], -a["spend"])):
        lines.append(
            f"| {a['verdict']} | {a['ad_name'].replace('|', '/')} | {result['cur']}{a['spend']:,.0f} | {a['cost_per_result'] if a['cost_per_result'] is not None else 'n/a'} "
            f"| {a['ctr'] if a['ctr'] is not None else 'n/a'} | {_pct(a['hook_rate'])} | {_pct(a['hold_rate'])} | {', '.join(a.get('flags', []))} |"
        )
    lines += [
        "",
        "## Next: watch and tag",
        "",
        "Watch every winner and loser. For each, note format, hook, messenger, awareness, desire, length, and editing traits.",
        "Then list what the winners share, what the losers share, and which of the five creative diversity levels the account is missing.",
    ]
    return "\n".join(lines) + "\n"
