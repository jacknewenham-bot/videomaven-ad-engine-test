"""The research report: how angles were ranked, what each video showed, and what's missing.

    python -m engine report RUN

Writes, in RUN/research/:
  ranking.csv   every angle with every factor behind its score (engine/scoring.py)
  video-reviews.csv  every reference video: six labels with confidence, four scores, quality,
                screened or not, and why (engine/videoreview.py)
  cells.csv     each ranked angle crossed with every format and hook in labels.json:
                the full grid of six labels, with the videos that already hit each cell
  picks.csv     each concept: its six labels, raw hits (videos sharing all six), screened
                matches, references, unreviewed videos, and its gaps
  sources.csv   every video once: its source key, file hash, aliases, and any duplicates
And two pages: visuals/scoring.html (the ranking, factor by factor) and
visuals/report.html (videos, picks, gaps, and the downloads).
"""

import csv
import json
from pathlib import Path

from . import dedupe, scoring, theme, videoreview
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e


def _labels(folder: Path) -> dict:
    try:
        return videoreview.taxonomy(folder)
    except (FileNotFoundError, ValueError):
        return {}


def _names(t: dict, key: str) -> list:
    return [(x["name"] if isinstance(x, dict) else x) for x in t.get(key, [])]


def _low(v) -> str:
    return str(v or "").strip().lower()


def _six(review: dict) -> tuple:
    lab = (review or {}).get("labels") or {}
    return tuple(_low((lab.get(k) or {}).get("value")) for k in videoreview.LABELS)


def ranking(folder: Path) -> list:
    p = folder / "research" / "angles.csv"
    if not p.exists():
        return []
    ranked = scoring.rank_file(p)
    scoring.write_csv(ranked, folder / "research" / "ranking.csv")
    return ranked


def cells(folder: Path, ranked: list, reviews: list, t: dict) -> list:
    formats, hooks = _names(t, "format"), _names(t, "hook")
    niche = (_names(t, "niche") or [""])[0]
    rows = []
    for r in ranked:
        for fmt in formats:
            for hk in hooks:
                key = (_low(r.get("niche") or niche), _low(r["audience"]), _low(r["awareness"]), _low(r["desire"]), _low(fmt), _low(hk))
                hits = [v for v in reviews if v["review"] and _six(v["review"]) == key]
                rows.append({"angle": r["id"], "score": r["score"], "niche": r.get("niche") or niche, "audience": r["audience"],
                             "awareness": r["awareness"], "desire": r["desire"], "format": fmt, "hook": hk,
                             "raw_hits": " ".join(v["id"] for v in hits), "screened": " ".join(v["id"] for v in hits if v["screened"])})
    _write(folder / "research" / "cells.csv", rows, ["angle", "score", "niche", "audience", "awareness", "desire", "format", "hook", "raw_hits", "screened"])
    return rows


def picks(folder: Path, reviews: list, t: dict) -> list:
    cpath = folder / "concepts.json"
    if not cpath.exists():
        return []
    concepts = json.loads(cpath.read_text(encoding="utf-8"))
    concepts = concepts.get("concepts", concepts) if isinstance(concepts, dict) else concepts
    state = Run(folder)._load()["stages"]
    chosen = set((state.get("cp3") or {}).get("picks") or [])
    style = json.loads((folder / "style.json").read_text(encoding="utf-8")) if (folder / "style.json").exists() else {}
    from . import media
    refs = sorted({media.find(folder, s) for s in (style.get("primary") or {}).get("sources", [])} - {None})
    niche = (_names(t, "niche") or [""])[0]
    unreviewed = [v["id"] for v in reviews if v["problems"]]
    rows = []
    for c in concepts:
        key = (_low(c.get("niche") or niche), _low(c.get("avatar") or c.get("audience")), _low(c.get("awareness")), _low(c.get("desire")), _low(c.get("format")), _low(c.get("hook")))
        hits = [v for v in reviews if v["review"] and _six(v["review"]) == key]
        screened = [v["id"] for v in hits if v["screened"]]
        near = [v["id"] for v in reviews if v["review"] and sum(a == b for a, b in zip(_six(v["review"]), key)) == 5]
        gaps = []
        if not c.get("hook"):
            gaps.append("no hook label")
        if not screened:
            gaps.append("no screened match" + (f"; five-label matches: {' '.join(near)}" if near else ""))
        if not str(c.get("proof", "")).strip():
            gaps.append("no proof to show")
        is_chosen = c.get("id") in chosen
        rows.append({"id": c.get("id"), "chosen": "yes" if is_chosen else "", "angle": c.get("angle", ""), "niche": c.get("niche") or niche,
                     "audience": c.get("avatar") or c.get("audience", ""), "awareness": c.get("awareness", ""), "desire": c.get("desire", ""),
                     "format": c.get("format", ""), "hook": c.get("hook", ""), "proof": c.get("proof", ""),
                     "raw_hits": " ".join(v["id"] for v in hits), "screened": " ".join(screened),
                     "refs": " ".join(refs) if is_chosen else "", "unreviewed": " ".join(unreviewed), "gaps": "; ".join(gaps)})
    _write(folder / "research" / "picks.csv", rows, ["id", "chosen", "angle", "niche", "audience", "awareness", "desire", "format", "hook", "proof",
                                                    "raw_hits", "screened", "refs", "unreviewed", "gaps"])
    return rows


def sources(folder: Path) -> tuple:
    rows = []
    dupes = dedupe.duplicates(folder)
    dupe_of = {i: ids for _, _, ids in dupes for i in ids}
    watch_root = folder / "research" / "watch"
    for d in sorted(p for p in watch_root.iterdir() if p.is_dir()) if watch_root.is_dir() else []:
        info = json.loads((d / "cuts.json").read_text(encoding="utf-8")) if (d / "cuts.json").exists() else {}
        f = json.loads((d / "findings.json").read_text(encoding="utf-8")) if (d / "findings.json").exists() else {}
        if info.get("ours"):
            continue
        rows.append({"id": d.name, "source_key": dedupe.canonical(f.get("source", "")), "source": f.get("source", ""),
                     "aliases": " ".join(f.get("aliases") or []), "sha256": info.get("sha256", ""),
                     "duplicate_of": " ".join(x for x in dupe_of.get(d.name, []) if x != d.name)})
    _write(folder / "research" / "sources.csv", rows, ["id", "source_key", "source", "aliases", "sha256", "duplicate_of"])
    return rows, dupes


def _write(path: Path, rows: list, cols: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _progress(run: Run):
    st = [s for _, s in run.status()]
    return (sum(1 for s in st if s in (DONE, APPROVED)), sum(1 for s in st if s != SKIPPED))


# ---------------- the scoring page ----------------

SCORING_CSS = """
.steps5{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));counter-reset:s}
.steps5 .card{position:relative;padding:18px 18px 16px}
.steps5 .card b{display:block;font-size:15px;margin-bottom:6px}
.steps5 .card p{margin:0;font-size:14px;color:var(--muted)}
.steps5 .n{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:999px;background:var(--mint);font-weight:700;font-size:13px;margin-bottom:10px}
.angle{display:grid;grid-template-columns:44px 1fr 120px;gap:16px;align-items:start;padding:20px 0;border-top:1px solid var(--line)}
.angle:last-child{border-bottom:1px solid var(--line)}
.angle .rk{font-family:var(--display);font-size:26px;line-height:1}
.angle h3{margin:0 0 6px;font-size:19px}
.angle .chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
.angle .sc{text-align:right}
.angle .sc b{display:block;font-size:30px;line-height:1;font-variant-numeric:tabular-nums}
.angle .sc span{font-size:12px;color:var(--muted)}
.meter{height:8px;border-radius:999px;background:rgba(20,21,26,.08);overflow:hidden;margin-top:10px}
.meter i{display:block;height:100%;background:var(--green)}
.fx{display:grid;gap:8px;grid-template-columns:repeat(4,minmax(0,1fr))}
@media (max-width:900px){.fx{grid-template-columns:repeat(2,minmax(0,1fr))}}
.angle>.cm-btn{top:auto;bottom:18px;right:0}
.fx div{border:1px solid var(--line);border-radius:12px;padding:9px 11px;background:#fff}
.fx small{display:block;font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.fx strong{font-size:16px;font-variant-numeric:tabular-nums}
.fx em{display:block;font-style:normal;font-size:12px;color:var(--muted)}
.fx .up strong{color:var(--green)}
.fx .down strong{color:#a5502b}
.angle details{margin-top:10px;font-size:13px;color:var(--muted)}
.angle details code{white-space:normal;word-break:break-word}
.pill.untapped{background:#14151a;color:#cbf3d9;border-color:#14151a}
@media (max-width:720px){.angle{grid-template-columns:32px 1fr}.angle .sc{grid-column:2;text-align:left}}
"""


def _fx(label: str, value: str, note: str = "", cls: str = "") -> str:
    return f"<div class='{cls}'><small>{_e(label)}</small><strong>{value}</strong>{f'<em>{_e(note)}</em>' if note else ''}</div>"


def scoring_page(folder: Path, ranked: list) -> Path:
    run = Run(folder)
    brand = run._load().get("brand", "")
    top = max((r["score"] for r in ranked), default=1) or 1
    untapped = [r for r in ranked if r["untapped"]]
    steps = [
        ("Demand", "How much buyers search and talk about it: 70% Google volume, 30% Reddit, on a log scale against the biggest audience."),
        ("Opportunity", "100 x value/5 x confidence, lifted up to 30% by demand. 6% off when three or more advertisers already run it."),
        ("Awareness x desire fit", "Problem-aware people count most (1.00), most-aware least (0.36). Desire fit: can the product deliver it?"),
        ("Evidence boost", "Up to 1.5x: 0.08 per buyer who raised it in calls, interviews, or reviews, 0.10 for answering a competitor complaint. No buyers yet is never a penalty."),
        ("Repeat", "Divided by 1 + the ads the brand already ran on it, so fresh angles win ties."),
    ]
    steps_html = "".join(f"<div class='card'><span class='n'>{i}</span><b>{_e(t)}</b><p>{_e(d)}</p></div>" for i, (t, d) in enumerate(steps, 1))
    rows = []
    for i, r in enumerate(ranked, 1):
        chips = (f"<span class='pill'>{_e(r['audience'])}</span><span class='pill'>{_e(r['awareness'].capitalize())} aware</span>"
                 + (f"<span class='pill'>{_e(r['desire'])}</span>" if r.get("desire") else "")
                 + ("<span class='pill untapped'>Untapped: no buyers or rivals yet</span>" if r["untapped"] else "")
                 + ("<span class='pill teal'>Best for this audience</span>" if r["first_for_audience"] else ""))
        demand_note = (f"Google {int(r['google_volume']):,} · Reddit {int(r['reddit_score']):,}" if r["demand_from"] == "measured"
                       else ("given" if r["demand_from"] == "given" else "no data"))
        boost_note = (f"{r['buyer_mentions']} buyer{'s' if r['buyer_mentions'] != 1 else ''}" + (" + complaint" if r["complaint_match"] else ""))
        fx = "".join([
            _fx("Demand", str(r["demand"]), demand_note),
            _fx("Value x confidence", f"{r['value']:g}/5 x {r['confidence']:g}"),
            _fx("Competition", f"x{r['competition']:g}", f"{r['advertisers']} advertiser{'s' if r['advertisers'] != 1 else ''}", "down" if r["competition"] < 1 else ""),
            _fx("Opportunity", f"{r['opportunity']:g}"),
            _fx("Awareness", f"x{r['awareness_w']:.2f}", r["awareness"], "down" if r["awareness_w"] < 0.9 else ""),
            _fx("Desire fit", f"x{r['desire_fit']:g}", "", "down" if r["desire_fit"] < 0.9 else ""),
            _fx("Evidence boost", f"x{r['boost']:g}", boost_note, "up" if r["boost"] > 1 else ""),
            _fx("Repeat", f"÷{r['prior_div']}", "ran before" if r["prior"] else "new", "down" if r["prior"] else ""),
        ])
        pct = max(2, round(100 * r["score"] / top))
        rows.append(
            f"<div class='angle' id='angle-{_e(r['id'])}' data-comment='angle:{_e(r['id'])}' data-comment-label='{_e(r['id'])}: {_e(r['angle'])}'>"
            f"<div class='rk'>{i}</div>"
            f"<div><h3>{_e(r['angle'])}</h3><div class='chips'>{chips}</div><div class='fx'>{fx}</div>"
            f"<details><summary>See the working</summary><code>{_e(scoring.line(r))}</code></details></div>"
            f"<div class='sc'><b>{r['score']:g}</b><span>score · {_e(r['id'])}</span><div class='meter'><i style='width:{pct}%'></i></div></div></div>")
    untapped_html = ""
    if untapped:
        names = ", ".join(f"{r['id']} ({r['audience']})" for r in untapped)
        untapped_html = (f"<div class='card tint' style='margin-top:20px'><span class='label'>Untapped</span>"
                         f"<p style='margin:6px 0 0'>{_e(names)}: nobody has bought on {'these' if len(untapped) > 1 else 'this'} yet and no competitor runs it. "
                         f"It ranks on demand, value, and fit alone. Worth a test if the buyer is real.</p></div>")
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">How the angles were ranked</span><span class="pill">{len(ranked)} angles</span>{f"<span class='pill'>{len(untapped)} untapped</span>" if untapped else ""}</div>
  <h1 data-enter="2">{('Why “' + _e(ranked[0]['angle']) + '” ranks first') if ranked else 'How the angles were ranked'}</h1>
  <p class="lead" data-enter="3">Every score is built the same way, in five steps. Each row shows every number that went in. Disagree with one? Leave a comment on that row and Claude picks it up.</p>
</div></section>
<div class="wrap">
<section><div class="section-head"><h2>The five steps</h2><p class="muted">Weights are editorial assumptions, relative within this run. They don't predict revenue.</p></div><div class="steps5">{steps_html}</div>{untapped_html}</section>
<section><div class="section-head"><h2>The ranking</h2><p class="muted">Best first. Open "See the working" for the full sum.</p></div>{''.join(rows) or "<p class='muted'>No angles yet. They arrive at the rank stage.</p>"}</section>
<section><div class="card tint next-up"><div><span class="label">The data</span><p class="lead" style="margin:4px 0 0">Every factor for every angle, in a spreadsheet.</p></div><div class="btn-row"><a class="btn" href="../research/ranking.csv" download>ranking.csv</a><a class="btn" href="report.html">The research report</a></div></div></section>
</div>"""
    out = folder / "visuals" / "scoring.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(theme.page(f"{brand}: how the angles were ranked", body, brand=brand, crumb="Ranking", progress=_progress(run),
                              extra_css=SCORING_CSS, home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    return out


# ---------------- the report page ----------------

REPORT_CSS = """
.tbl{width:100%;border-collapse:collapse;font-size:14px}
.tbl th{text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line)}
.tbl td{padding:10px;border-bottom:1px solid var(--line);vertical-align:top}
.tbl .ok{color:var(--green);font-weight:600}
.tbl .no{color:#a5502b;font-weight:600}
.scroll-x{overflow-x:auto}
.gap{display:inline-block;background:#fbe9df;color:#7a3618;border-radius:999px;padding:2px 10px;margin:2px 4px 2px 0;font-size:12px}
.nogap{color:var(--green);font-size:13px}
.stats{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.stats .card b{display:block;font-size:28px;line-height:1.1}
.stats .card span{font-size:13px;color:var(--muted)}
"""


def report_page(folder: Path, ranked, reviews, cell_rows, pick_rows, src_rows, dupes) -> Path:
    run = Run(folder)
    brand = run._load().get("brand", "")
    screened = [v for v in reviews if v["screened"]]
    filled = {(c["angle"], c["format"], c["hook"]) for c in cell_rows if c["screened"]}
    stats = "".join(f"<div class='card'><b>{v}</b><span>{_e(k)}</span></div>" for v, k in [
        (len(reviews), "videos reviewed"), (len(screened), "screened matches"), (len([v for v in reviews if v["problems"]]), "not reviewed yet"),
        (len(cell_rows), "angle, format, and hook combinations"), (len(filled), "combinations with a proven video"), (len(dupes), "duplicates caught")])
    with_ref = [p["id"] for p in pick_rows if p["screened"]]
    without = [p["id"] for p in pick_rows if not p["screened"]]
    summary = []
    if with_ref:
        summary.append(f"{', '.join(with_ref)} {'have' if len(with_ref) > 1 else 'has'} a proven video to copy: a screened match on all six labels.")
    if without:
        summary.append(f"{', '.join(without)} {'don’t' if len(without) > 1 else 'doesn’t'} yet. Find one, or treat {'them' if len(without) > 1 else 'it'} as a riskier test.")
    if reviews:
        summary.append(f"{len(screened)} of {len(reviews)} videos passed every rule; the table below says exactly why the rest didn’t.")
    if dupes:
        summary.append(f"{len(dupes)} duplicate{'s' if len(dupes) > 1 else ''} caught and counted once.")
    summary_html = f"<div class='card tint'><span class='label'>What this means</span><p class='lead' style='margin:6px 0 0'>{_e(' '.join(summary))}</p></div>" if summary else ""
    reviews = sorted(reviews, key=lambda v: (not v["screened"], v["problems"] != [], -(v["quality"] or 0)))
    vrows = []
    for v in reviews:
        rv = v["review"] or {}
        lab = rv.get("labels") or {}
        labels = " · ".join(f"{_e((lab.get(k) or {}).get('value', '?'))} <span class='muted'>{float((lab.get(k) or {}).get('confidence') or 0):.2f}</span>" for k in videoreview.LABELS) if lab else "<span class='muted'>no review yet</span>"
        status = "<span class='ok'>Screened</span>" if v["screened"] else "<span class='no'>Not screened</span>"
        why = "".join(f"<span class='gap'>{_e(x)}</span>" for x in v["reasons"]) or "<span class='nogap'>Passes every rule</span>"
        vrows.append(f"<tr data-comment='video:{_e(v['id'])}' data-comment-label='Video {_e(v['id'])}'><td><a href='videos.html'>{_e(v['id'])}</a><br><span class='muted'>{_e(v['kind'])}</span></td>"
                     f"<td>{status}<br><span class='muted'>quality {'' if v['quality'] is None else v['quality']}</span></td><td>{labels}</td><td>{why}</td></tr>")
    prows = []
    for p in pick_rows:
        gaps = "".join(f"<span class='gap'>{_e(g)}</span>" for g in p["gaps"].split("; ") if g) or "<span class='nogap'>No gaps</span>"
        prows.append(f"<tr data-comment='pick:{_e(p['id'])}' data-comment-label='Concept {_e(p['id'])}'><td><b>{_e(p['id'])}</b>{' <span class=\"pill teal\">chosen</span>' if p['chosen'] else ''}<br>{_e(p['angle'])}</td>"
                     f"<td>{_e(p['audience'])} · {_e(p['awareness'])} · {_e(p['desire'])} · {_e(p['format'])} · {_e(p['hook'] or '?')}</td>"
                     f"<td>{_e(p['screened'] or '0')}<br><span class='muted'>raw hits {_e(p['raw_hits'] or '0')}</span></td><td>{gaps}</td></tr>")
    dupe_html = "".join(f"<li>{'Same file' if k == 'file' else 'Same source'}: {_e(' and '.join(ids))}. Counted once.</li>" for k, _, ids in dupes)
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Research report</span></div>
  <h1 data-enter="2">What the research found, and what's missing</h1>
  <p class="lead" data-enter="3">Every video was asked the same ten questions. A video only counts as a match when all six labels agree and it clears the quality bar. Gaps are listed, not hidden.</p>
</div></section>
<div class="wrap">
<section>{summary_html}<div class="stats" style="margin-top:16px">{stats}</div></section>
<section><div class="section-head"><h2>Concepts and their gaps</h2><p class="muted">A screened match shares all six labels with the concept and passes every rule.</p></div>
<div class="scroll-x"><table class="tbl"><thead><tr><th>Concept</th><th>Six labels</th><th>Screened matches</th><th>Gaps</th></tr></thead><tbody>{''.join(prows) or "<tr><td colspan=4 class='muted'>No concepts yet.</td></tr>"}</tbody></table></div></section>
<section><div class="section-head"><h2>Every video, reviewed</h2><p class="muted">Niche · audience · awareness · desire · format · hook, each with its confidence.</p></div>
<div class="scroll-x"><table class="tbl"><thead><tr><th>Video</th><th>Result</th><th>Labels</th><th>Why</th></tr></thead><tbody>{''.join(vrows) or "<tr><td colspan=4 class='muted'>No videos reviewed yet.</td></tr>"}</tbody></table></div></section>
{f"<section><div class='section-head'><h2>Duplicates caught</h2></div><ul>{dupe_html}</ul></section>" if dupes else ""}
<section><div class="section-head"><h2>Downloads</h2><p class="muted">The full tables, for a spreadsheet.</p></div><div class="btn-row">
<a class="btn" href="../research/ranking.csv" download>ranking.csv</a><a class="btn" href="../research/video-reviews.csv" download>video-reviews.csv</a>
<a class="btn" href="../research/cells.csv" download>cells.csv</a><a class="btn" href="../research/picks.csv" download>picks.csv</a><a class="btn" href="../research/sources.csv" download>sources.csv</a>
<a class="btn primary" href="scoring.html">How the angles were ranked</a></div></section>
</div>"""
    out = folder / "visuals" / "report.html"
    out.write_text(theme.page(f"{brand}: research report", body, brand=brand, crumb="Research report", progress=_progress(run),
                              extra_css=REPORT_CSS, home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    return out


def build(run_folder) -> dict:
    folder = Path(run_folder)
    t = _labels(folder)
    ranked = ranking(folder)
    reviews = videoreview.load(folder)
    videoreview.write_csv(folder)
    cell_rows = cells(folder, ranked, reviews, t) if t else []
    pick_rows = picks(folder, reviews, t)
    src_rows, dupes = sources(folder)
    scoring_page(folder, ranked)
    from . import matrix as mx
    mx.page(folder)
    from . import activity
    activity.page(folder)
    page = report_page(folder, ranked, reviews, cell_rows, pick_rows, src_rows, dupes)
    return {"angles": len(ranked), "reviews": len(reviews), "screened": sum(1 for v in reviews if v["screened"]),
            "cells": len(cell_rows), "picks": len(pick_rows), "duplicates": len(dupes), "page": page}
