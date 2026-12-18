"""What Claude searched and scraped online, in plain view.

    ./wma searched RUN --source "Trustpilot" --what "competitor reviews" \
        --query "Brand A" --found 42 [--url LINK] [--usd 0.04 --provider treg --tool reviews]
    ./wma research RUN        -> visuals/research.html

Every search, scrape, and pull gets one line in RUN/research/activity.csv: when, the stage,
where, what for, the exact query, how many results came back, a link, and the cost (a paid
line also goes into costs.csv). The page shows that log next to what each source turned up,
read from the research files: competitor reviews, your reviews, Reddit and Google, the Ad
Library, your ad account, search volume, and the videos watched, each with links back.
"""

import csv
import json
import time
from collections import Counter
from pathlib import Path

from . import theme
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e
FIELDS = ["at", "stage", "source", "what", "query", "found", "link", "usd", "note"]


def _path(folder) -> Path:
    return Path(folder) / "research" / "activity.csv"


def log(folder, source: str, what: str, query: str = "", found: int = 0, link: str = "", usd: float = 0.0,
        note: str = "", provider: str = "", tool: str = "") -> dict:
    folder = Path(folder)
    run = Run(folder)
    nxt = run.next_stage()
    row = {"at": time.strftime("%Y-%m-%d %H:%M"), "stage": nxt.id if nxt else "", "source": source, "what": what,
           "query": query, "found": int(found or 0), "link": link, "usd": f"{float(usd or 0):.4f}", "note": note}
    p = _path(folder)
    p.parent.mkdir(parents=True, exist_ok=True)
    if int(found or 0) < 0:
        raise ValueError("found can't be below zero.")
    if float(usd or 0) != 0:
        from . import costs
        costs.check(folder, float(usd))  # before anything is written
    new = not p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    if float(usd or 0) > 0:
        from . import costs
        costs.log(folder, provider or source, tool or what, float(usd), note or query)
    return row


def entries(folder) -> list:
    p = _path(folder)
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _csv(folder: Path, name: str) -> list:
    p = folder / "research" / name
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _link(url: str, text: str) -> str:
    if str(url).startswith(("http://", "https://")):
        return f"<a href='{_e(url)}' target='_blank' rel='noopener'>{_e(text)}</a>"
    return _e(text)


def _quotes(rows: list, n: int = 3, field: str = "text") -> str:
    items = []
    for r in rows[:n]:
        t = str(r.get(field) or r.get("text") or "").strip()
        if not t:
            continue
        short = t if len(t) <= 140 else t[:137].rsplit(" ", 1)[0] + "…"
        src = " · ".join(x for x in (r.get("competitor") or r.get("advertiser") or r.get("group") or "", r.get("source", "")) if x)
        items.append(f"<li>“{_e(short)}” <span class='muted'>{_link(r.get('url', ''), src or 'source')}</span></li>")
    return f"<ul class='quotes'>{''.join(items)}</ul>" if items else ""


def sources(folder) -> list:
    """One card per source the research touched, with counts, breakdowns, and examples."""
    folder = Path(folder)
    cards = []
    rv = _csv(folder, "reviews.csv")
    if rv:
        neg = [r for r in rv if _rating(r) <= 3]
        by = Counter(r.get("competitor", "") for r in rv)
        sites = Counter(r.get("source", "") for r in rv)
        from . import reviews as rvm
        tpath = folder / "research" / "complaint-themes.json"
        th = rvm.themes(neg, samples=0, theme_map=json.loads(tpath.read_text(encoding="utf-8"))) if (neg and tpath.exists()) else []
        th = [t for t in th if t["theme"] != "other"]
        cards.append({"key": "competitor-reviews", "title": "Competitor reviews", "why": "Where competitors lose: complaints become hooks.",
                      "count": len(rv), "unit": "reviews",
                      "facts": [f"{len(neg)} negative (3 stars or less)", "From " + ", ".join(f"{k} ({v})" for k, v in sites.most_common()),
                                "Competitors: " + ", ".join(f"{k} ({v})" for k, v in by.most_common())]
                      + ([f"Top complaints: " + ", ".join(f"{t['theme']} ({t['count']})" for t in th[:3])] if th else []),
                      "examples": _quotes(neg)})
    own = _csv(folder, "own-reviews.csv")
    if own:
        pos = [r for r in own if _rating(r) >= 4]
        sites = Counter(r.get("source", "") for r in own)
        cards.append({"key": "own-reviews", "title": "Your reviews", "why": "Where you win, in customers' own words.",
                      "count": len(own), "unit": "reviews",
                      "facts": [f"{len(pos)} positive (4 stars or more)", "From " + ", ".join(f"{k} ({v})" for k, v in sites.most_common())],
                      "examples": _quotes(pos)})
    ls = _csv(folder, "listening.csv")
    if ls:
        src = Counter(r.get("source", "") for r in ls)
        grp = Counter((r.get("group") or "").strip() for r in ls if r.get("group"))
        cards.append({"key": "listening", "title": "Reddit and Google", "why": "Open listening before any ICP was set: who talks about the problem, and how.",
                      "count": len(ls), "unit": "posts and threads",
                      "facts": ["From " + ", ".join(f"{k} ({v})" for k, v in src.most_common()),
                                f"{len(grp)} groups: " + ", ".join(f"{k} ({v})" for k, v in grp.most_common())],
                      "examples": _quotes(ls, field="text")})
    ads = _csv(folder, "competitor-ads.csv")
    if ads:
        fit = [r for r in ads if str(r.get("fit_icp", "")).lower() == "yes"]
        adv = Counter(r.get("advertiser", "") for r in ads)
        cards.append({"key": "ad-library", "title": "Meta Ad Library", "why": "A broad keyword search, sorted by Gemini for fit to our buyers, even when the offer differs.",
                      "count": len(ads), "unit": "ads",
                      "facts": [f"{len(fit)} fit our buyers, {len(ads) - len(fit)} set aside", f"{len(adv)} advertisers: " + ", ".join(f"{k} ({v})" for k, v in adv.most_common(6))],
                      "examples": _quotes(fit)})
    own_ads = _csv(folder, "ads-export.csv")
    if own_ads:
        from . import ads_audit
        spend = 0.0
        for r in own_ads:
            for k, v in r.items():
                if k and "spent" in k.lower():
                    spend += ads_audit._num(v) or 0  # RM1,234.50 and $1,234 both read
        cur = ads_audit.currency(own_ads)
        cards.append({"key": "ad-account", "title": "Your ad account", "why": "What's working now: every ad's numbers, and every video watched.",
                      "count": len(own_ads), "unit": "ads", "facts": [f"{cur}{spend:,.0f} spent across them"] + (["See the audit: what won and what lost"] if (folder / "visuals" / "ads-audit.html").exists() else []),
                      "examples": "", "href": "ads-audit.html" if (folder / "visuals" / "ads-audit.html").exists() else "", "href_label": "Open the ads audit"})
    angles = _csv(folder, "angles.csv")
    vol = {}
    for r in angles:
        a = (r.get("audience") or r.get("avatar") or "").strip()
        if r.get("google_volume") not in (None, ""):
            vol[a] = max(vol.get(a, 0), float(r["google_volume"]))
    if vol:
        cards.append({"key": "search-volume", "title": "Google search volume", "why": "Monthly searches, in each buyer group's own words.",
                      "count": int(sum(vol.values())), "unit": "monthly searches",
                      "facts": [f"{k}: {int(v):,}" for k, v in sorted(vol.items(), key=lambda kv: -kv[1])], "examples": "", "href": "scoring.html", "href_label": "See how it fed the ranking"})
    from . import findings as fnd
    vids = fnd.load(folder)
    if vids:
        kinds = Counter((i["findings"].get("kind") or "other") for i in vids)
        cards.append({"key": "videos", "title": "Videos watched", "why": "Each one watched frame by frame and given the same ten-question review.",
                      "count": len(vids), "unit": "videos", "facts": [", ".join(f"{k} ({v})" for k, v in kinds.most_common())],
                      "examples": "", "href": "videos.html", "href_label": "Watch them all"})
    return cards


def _rating(r) -> float:
    try:
        return float(r.get("rating") or 0)
    except ValueError:
        return 0.0


CSS = """
.src-grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr))}
.src{display:flex;flex-direction:column;gap:8px}
.src .num{font-size:34px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums}
.src .num small{font-size:14px;font-weight:500;color:var(--muted);margin-left:6px}
.src ul.facts{margin:0;padding-left:18px;font-size:14px}
.src ul.quotes{margin:4px 0 0;padding:0;list-style:none;display:grid;gap:8px;font-size:14px}
.src ul.quotes li{background:#fff;border:1px solid var(--line);border-radius:12px;padding:8px 10px}
.tbl{width:100%;border-collapse:collapse;font-size:14px}
.tbl th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line)}
.tbl td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
.scroll-x{overflow-x:auto}
.stats{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.stats .card b{display:block;font-size:28px;line-height:1.1}
.stats .card span{font-size:13px;color:var(--muted)}
"""


def page(run_folder) -> Path:
    folder = Path(run_folder)
    run = Run(folder)
    brand = run._load().get("brand", "")
    st = [s for _, s in run.status()]
    progress = (sum(1 for s in st if s in (DONE, APPROVED)), sum(1 for s in st if s != SKIPPED))
    cards = sources(folder)
    log_rows = entries(folder)
    spend = 0.0
    cp = folder / "costs.csv"
    if cp.exists():
        with cp.open(newline="", encoding="utf-8") as f:
            from . import costs
            spend = costs.total(folder)
    items = sum(c["count"] for c in cards if c["unit"] != "monthly searches")
    stats = "".join(f"<div class='card'><b>{v}</b><span>{_e(k)}</span></div>" for v, k in [
        (len(log_rows), "searches and pulls logged"), (len(cards), "sources"), (f"{items:,}", "items found"), (f"${spend:,.2f}", "spent on data")])
    html = []
    for c in cards:
        more = f"<p style='margin:4px 0 0'><a href='{_e(c['href'])}'>{_e(c.get('href_label') or 'Open')}</a></p>" if c.get("href") else ""
        html.append(f"<div class='card src' id='{_e(c['key'])}' data-comment='source:{_e(c['key'])}' data-comment-label='{_e(c['title'])}'><span class='label'>{_e(c['title'])}</span>"
                    f"<div class='num'>{c['count']:,}<small>{_e(c['unit'])}</small></div><p class='muted' style='margin:0'>{_e(c['why'])}</p>"
                    f"<ul class='facts'>{''.join(f'<li>{_e(x)}</li>' for x in c['facts'])}</ul>{c['examples']}{more}</div>")
    rows = "".join(f"<tr data-comment='search:{i}' data-comment-label='{_e(r.get('source'))}: {_e(r.get('query'))}'><td class='muted'>{_e(r.get('at'))}</td><td>{_e(r.get('source'))}</td>"
                   f"<td>{_e(r.get('what'))}</td><td>{_link(r.get('link', ''), r.get('query') or '(link)')}</td><td>{_e(r.get('found'))}</td>"
                   f"<td>{'' if float(r.get('usd') or 0) == 0 else '$' + format(float(r['usd']), '.2f')}</td></tr>" for i, r in enumerate(reversed(log_rows)))
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Research activity</span><span class="pill">{len(cards)} sources</span></div>
  <h1 data-enter="2">What Claude searched and scraped</h1>
  <p class="lead" data-enter="3">Every source the research touched, what came back, and examples with links, so you can check them yourself. Something missing or wrong? Comment on that source.</p>
</div></section>
<div class="wrap">
<section><div class="stats">{stats}</div></section>
<section><div class="section-head"><h2>What each source turned up</h2><p class="muted">Counts, the breakdown, and a few real examples, each linked to where it came from.</p></div>
<div class="src-grid">{''.join(html) or "<p class='muted'>Nothing searched yet. Sources appear here as the research runs.</p>"}</div></section>
<section><div class="section-head"><h2>Every search, newest first</h2><p class="muted">Where, what for, the exact query, how many results, and the cost.</p></div>
<div class="scroll-x"><table class="tbl"><thead><tr><th>When</th><th>Where</th><th>What</th><th>Query</th><th>Found</th><th>Cost</th></tr></thead>
<tbody>{rows or "<tr><td colspan=6 class='muted'>No searches logged yet.</td></tr>"}</tbody></table></div></section>
</div>"""
    out = folder / "visuals" / "research.html"
    out.parent.mkdir(exist_ok=True)
    theme.write(out, theme.page(f"{brand}: research activity", body, brand=brand, crumb="Research activity", progress=progress, extra_css=CSS,
                              home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    return out


def summary(folder) -> list:
    """[(title, count, unit)] for the journey page."""
    return [(c["title"], c["count"], c["unit"], c["key"]) for c in sources(folder)]
