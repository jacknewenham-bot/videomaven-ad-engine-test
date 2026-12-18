"""The opportunity matrix: the research laid out on the labels it measured.

    python -m engine matrix RUN   -> visuals/matrix.html (also built by `score RUN` and `report RUN`)

1. Audience x awareness. One row per buyer group, one column per awareness stage. Each cell
   holds its angles (by desire) with their scores, shaded by the best score in the cell, and
   shows the evidence behind it: buyer mentions, search demand, advertisers already there,
   videos reviewed, and screened matches. Untapped cells are marked; empty cells are gaps.
   Concepts sit in the cell they target, with their scorecard total.
2. Format x hook, for each of the top angles: how many reviewed videos used each combination,
   which ones are proven (screened) for that angle, and where the concepts are.

Every number comes from research/angles.csv, the structured video reviews, concepts.json,
and the scorecard. Nothing is estimated on the page.
"""

import json
from pathlib import Path

from . import scoring, theme, videoreview
from .run import Run

_e = theme.e
STAGES = ["unaware", "problem", "solution", "product", "most"]
STAGE_LABEL = {"unaware": "Unaware", "problem": "Problem aware", "solution": "Solution aware", "product": "Product aware", "most": "Most aware"}


def _low(v):
    return str(v or "").strip().lower()


def _names(t, key):
    return [(x["name"] if isinstance(x, dict) else x) for x in t.get(key, [])]


def _concepts(folder: Path) -> list:
    p = folder / "concepts.json"
    if not p.exists():
        return []
    c = json.loads(p.read_text(encoding="utf-8"))
    return c.get("concepts", c) if isinstance(c, dict) else c


def data(run_folder) -> dict:
    folder = Path(run_folder)
    ranked = scoring.rank_file(folder / "research" / "angles.csv") if (folder / "research" / "angles.csv").exists() else []
    try:
        t = videoreview.taxonomy(folder)
    except (FileNotFoundError, ValueError):
        t = {}
    reviews = [r for r in videoreview.load(folder) if r["review"] and not r["problems"]]
    concepts = _concepts(folder)
    totals = {}
    try:
        from . import scorecard
        totals = {c["id"]: c["total"] for c in scorecard.evaluate(folder)}
    except Exception:
        pass
    chosen = set((Run(folder)._load()["stages"].get("cp3") or {}).get("picks") or [])

    def lab(r, k):
        return _low(((r["review"].get("labels") or {}).get(k) or {}).get("value"))

    audiences = list(dict.fromkeys([r["audience"] for r in ranked] + _names(t, "audience")))
    cells = {}
    for a in audiences:
        for s in STAGES:
            angles = [r for r in ranked if _low(r["audience"]) == _low(a) and r["awareness"] == s]
            vids = [r for r in reviews if lab(r, "audience") == _low(a) and lab(r, "awareness") == s]
            cs = [c for c in concepts if _low(c.get("avatar") or c.get("audience")) == _low(a) and _low(c.get("awareness")) == s]
            cells[(a, s)] = {"angles": angles, "videos": [v["id"] for v in vids], "screened": [v["id"] for v in vids if v["screened"]],
                             "concepts": [{"id": c.get("id"), "total": totals.get(c.get("id")), "chosen": c.get("id") in chosen} for c in cs]}
    top = max((r["score"] for r in ranked), default=0) or 1
    # format x hook for the top three angles
    formats, hooks = _names(t, "format"), _names(t, "hook")
    grids = []
    for r in ranked[:3]:
        g = {}
        for f in formats:
            for h in hooks:
                same = [v for v in reviews if lab(v, "format") == _low(f) and lab(v, "hook") == _low(h)]
                fit = [v for v in same if lab(v, "audience") == _low(r["audience"]) and lab(v, "awareness") == r["awareness"]]
                cs = [c["id"] for c in concepts if _low(c.get("avatar") or c.get("audience")) == _low(r["audience"])
                      and _low(c.get("awareness")) == r["awareness"] and _low(c.get("format")) == _low(f) and _low(c.get("hook")) == _low(h)]
                g[(f, h)] = {"used": len(same), "fit": [v["id"] for v in fit], "proven": [v["id"] for v in fit if v["screened"]], "concepts": cs}
        grids.append({"angle": r, "cells": g})
    return {"ranked": ranked, "audiences": audiences, "cells": cells, "top": top, "formats": formats, "hooks": hooks, "grids": grids,
            "reviews": len(reviews), "concepts": len(concepts)}


CSS = """
.mx{width:100%;border-collapse:separate;border-spacing:6px;table-layout:fixed;min-width:860px}
.mx th{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:600;text-align:left;padding:4px 6px}
.mx th.aud{width:170px;text-transform:none;letter-spacing:0;font-size:15px;color:var(--ink);vertical-align:top;padding-top:12px}
.mx td{vertical-align:top;border-radius:14px;padding:10px;min-height:96px;border:1px solid var(--line);background:#fff;position:relative}
.mx td.empty{background:transparent;border-style:dashed;color:var(--muted);font-size:12px}
.mx .ang{display:flex;flex-direction:column;gap:2px;font-size:13px;line-height:1.3;margin-bottom:8px}
.mx .ang b{font-size:22px;line-height:1.1;font-variant-numeric:tabular-nums}
.mx .ang small{opacity:.85;font-size:12px}
.mx a.ang{color:inherit;text-decoration:none}
.mx a.ang:hover span{text-decoration:underline}
.mech{list-style:none;margin:0;padding:0;display:grid;gap:8px;grid-template-columns:repeat(5,minmax(0,1fr))}
@media (max-width:1100px){.mech{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:520px){.mech{grid-template-columns:1fr}}
.mech li{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:#fff;display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--muted)}
.mech li b{font-size:14px;color:var(--ink)}
.mx .ang span{font-weight:600}
.mx .ev{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.mx .ev i{font-style:normal;font-size:11px;border-radius:999px;padding:2px 7px;background:rgba(20,21,26,.06);color:var(--ink)}
.mx .ev i.ok{background:var(--mint)}
.mx .ev i.new{background:var(--ink);color:var(--mint)}
.mx .cc{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.mx .cc a{font-size:12px;font-weight:600;border:1px solid var(--ink);border-radius:999px;padding:2px 8px;text-decoration:none;background:var(--paper)}
.mx .cc a.pick{background:var(--ink);color:var(--paper)}
.scroll-x{overflow-x:auto;padding-bottom:6px}
.legend{display:flex;flex-wrap:wrap;gap:10px 18px;font-size:13px;color:var(--muted);margin:10px 0 0}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend .sw{width:16px;height:16px;border-radius:5px;border:1px solid var(--line)}
.fh{width:100%;border-collapse:separate;border-spacing:4px;min-width:720px}
.fh th{font-size:12px;color:var(--muted);font-weight:600;text-align:left;padding:4px}
.fh th.f{font-size:14px;color:var(--ink);font-weight:500;white-space:nowrap}
.fh td{text-align:center;border-radius:10px;padding:8px 4px;font-size:13px;border:1px solid var(--line);background:#fff;font-variant-numeric:tabular-nums}
.fh td.zero{background:transparent;color:rgba(20,21,26,.3)}
.fh td.fit{background:#e4f5ea}
.fh td.proven{background:var(--mint);border-color:var(--green);font-weight:700}
.fh td .cpt{display:block;font-size:11px;font-weight:700;margin-top:2px}
.tabs{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}
.tabs button{font:600 14px var(--font);border:1px solid var(--ink);background:transparent;border-radius:999px;padding:8px 14px;cursor:pointer}
.tabs button[aria-selected=true]{background:var(--ink);color:var(--paper)}
.js-tabs .grid-pane[hidden]{display:none}
"""

SCRIPT = """
(function(){var root=document.querySelector('.fh-wrap');if(!root)return;root.classList.add('js-tabs');
var bs=[].slice.call(root.querySelectorAll('.tabs button')),ps=[].slice.call(root.querySelectorAll('.grid-pane'));
function show(i){bs.forEach(function(b,n){b.setAttribute('aria-selected',n===i)});ps.forEach(function(p,n){p.hidden=n!==i});}
bs.forEach(function(b,i){b.addEventListener('click',function(){show(i)})});if(bs.length)show(0);})();
"""


def _total(x: dict) -> str:
    return f" · {x['total']}" if x.get("total") is not None else ""


STEPS = [
    ("Demand", "70% Google searches + 30% Reddit, log scale, per buyer group"),
    ("Opportunity", "100 x value/5 x confidence x (0.70 + 0.30 x demand); 6% off with 3+ advertisers"),
    ("Awareness x desire fit", "problem 1.00, solution 0.95, product 0.62, unaware 0.54, most 0.36; x fit"),
    ("Evidence boost", "up to 1.5x for buyer mentions and complaint matches, never a penalty"),
    ("Repeat", "divided by 1 + ads already run on it"),
]


def steps_html() -> str:
    items = "".join(f"<li><b>{i}. {_e(t)}</b><span>{_e(x)}</span></li>" for i, (t, x) in enumerate(STEPS, 1))
    return f"<ol class='mech'>{items}</ol>"


def _shade(score: float, top: float) -> str:
    a = max(0.06, min(0.75, score / top * 0.75))
    return f"background:rgba(52,122,80,{a:.2f});" + ("color:#fff;" if a > 0.45 else "")


def page(run_folder) -> Path:
    folder = Path(run_folder)
    run = Run(folder)
    brand = run._load().get("brand", "")
    d = data(folder)
    st = [s for _, s in run.status()]
    from .run import APPROVED, DONE, SKIPPED
    progress = (sum(1 for s in st if s in (DONE, APPROVED)), sum(1 for s in st if s != SKIPPED))
    head = "".join(f"<th>{_e(STAGE_LABEL[s])}</th>" for s in STAGES)
    rows = []
    filled = gaps = 0
    for a in d["audiences"]:
        tds = []
        for s in STAGES:
            c = d["cells"][(a, s)]
            if not c["angles"] and not c["videos"] and not c["concepts"]:
                gaps += 1
                tds.append(f"<td class='empty' data-comment='cell:{_e(a)}|{s}' data-comment-label='{_e(a)}, {s} aware'>No angle yet</td>")
                continue
            filled += 1
            best = max((r["score"] for r in c["angles"]), default=0)
            angs = "".join(f"<a class='ang' href='scoring.html#angle-{_e(r['id'])}' title='{_e(scoring.line(r))}'><b>{r['score']:g}</b><span>{_e(r['desire'] or '')}</span><small>{_e(r['id'])}: {_e(r['angle'])}</small></a>" for r in c["angles"])
            r0 = max(c["angles"], key=lambda r: r["score"]) if c["angles"] else None
            ev = []
            if r0:
                ev.append(f"<i>demand {r0['demand']}</i>")
                ev.append(f"<i>{r0['buyer_mentions']} buyer{'s' if r0['buyer_mentions'] != 1 else ''}</i>")
                ev.append(f"<i>{r0['advertisers']} advertiser{'s' if r0['advertisers'] != 1 else ''}</i>")
                if r0["untapped"]:
                    ev.append("<i class='new'>untapped</i>")
            if c["videos"]:
                ev.append(f"<i>{len(c['videos'])} video{'s' if len(c['videos']) != 1 else ''}</i>")
            if c["screened"]:
                ev.append(f"<i class='ok'>{len(c['screened'])} proven</i>")
            cc = "".join(f"<a class='{'pick' if x['chosen'] else ''}' href='scorecard.html'>{_e(x['id'])}{_total(x)}</a>" for x in c["concepts"])
            style = _shade(best, d["top"]) if best else ""
            tds.append(f"<td style='{style}' data-comment='cell:{_e(a)}|{s}' data-comment-label='{_e(a)}, {s} aware'>{angs or '<small>Videos only, no angle</small>'}"
                       f"<div class='ev'>{''.join(ev)}</div>{f'<div class=cc>{cc}</div>' if cc else ''}</td>")
        rows.append(f"<tr><th class='aud'>{_e(a)}</th>{''.join(tds)}</tr>")
    # format x hook panes
    tabs, panes = [], []
    for i, g in enumerate(d["grids"]):
        r = g["angle"]
        tabs.append(f"<button type='button' aria-selected='{'true' if i == 0 else 'false'}'>{i + 1}. {_e(r['angle'])}</button>")
        hh = "".join(f"<th>{_e(h)}</th>" for h in d["hooks"])
        body = []
        for f in d["formats"]:
            tds = []
            for h in d["hooks"]:
                c = g["cells"][(f, h)]
                cls = "proven" if c["proven"] else ("fit" if c["fit"] else ("zero" if not c["used"] else ""))
                title = f"{c['used']} reviewed video(s) use this; {len(c['fit'])} for this audience and stage" + (f"; proven: {', '.join(c['proven'])}" if c["proven"] else "")
                cpt = f"<span class='cpt'>{_e(' '.join(c['concepts']))}</span>" if c["concepts"] else ""
                tds.append(f"<td class='{cls}' title='{_e(title)}' data-comment='fh:{_e(r['id'])}|{_e(f)}|{_e(h)}' data-comment-label='{_e(r['id'])}: {_e(f)} x {_e(h)}'>{c['used'] or '·'}{cpt}</td>")
            body.append(f"<tr><th class='f'>{_e(f)}</th>{''.join(tds)}</tr>")
        panes.append(f"<div class='grid-pane'{'' if i == 0 else ' hidden'}><p class='muted' style='margin:0 0 8px'>{_e(r['audience'])} · {_e(r['awareness'])} aware · {_e(r['desire'])} · score {r['score']:g}</p>"
                     f"<div class='scroll-x'><table class='fh'><thead><tr><th></th>{hh}</tr></thead><tbody>{''.join(body)}</tbody></table></div></div>")
    best = d["ranked"][0] if d["ranked"] else None
    untapped = [r for r in d["ranked"] if r["untapped"]]
    lines = []
    if best:
        lines.append(f"The strongest cell is {best['audience']}, {best['awareness']} aware: “{best['angle']}” scores {best['score']:g}.")
    if untapped:
        lines.append(f"{len(untapped)} untapped: " + ", ".join(f"{r['audience']} ({r['awareness']})" for r in untapped) + ", with no buyers or rivals yet.")
    lines.append(f"{filled} of {filled + gaps} cells have something in them; the dashed ones are gaps nobody has worked yet.")
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Opportunity matrix</span><span class="pill">{len(d['ranked'])} angles</span><span class="pill">{d['reviews']} videos reviewed</span><span class="pill">{d['concepts']} concepts</span></div>
  <h1 data-enter="2">Where the opportunities are</h1>
  <p class="lead" data-enter="3">{_e(' '.join(lines))}</p>
</div></section>
<div class="wrap">
<section><div class="section-head"><h2>How every cell is scored</h2><p class="muted">The same five steps for every angle. Hover a score for its working, or click it for every factor.</p></div>{steps_html()}</section>
<section><div class="section-head"><h2>Buyer group x awareness</h2><p class="muted">Darker green scores higher. Each cell shows its angles, the evidence, and any concept aimed at it.</p></div>
<div class="scroll-x"><table class="mx"><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(rows) or "<tr><td class='empty'>No angles yet. They arrive at the rank stage.</td></tr>"}</tbody></table></div>
<div class="legend"><span><i class="sw" style="background:rgba(52,122,80,.7)"></i>high score</span><span><i class="sw" style="background:rgba(52,122,80,.15)"></i>low score</span>
<span><i class="sw" style="border-style:dashed"></i>gap: no angle yet</span><span><i class="sw" style="background:var(--mint)"></i>proven: a screened video matches</span>
<span><i class="sw" style="background:var(--ink)"></i>concept picked</span></div>
<p style="margin:14px 0 0"><a href="scoring.html">How each score is built, factor by factor</a></p></section>
<section class="fh-wrap"><div class="section-head"><h2>Format x hook, for the top angles</h2><p class="muted">Numbers are reviewed videos using that combination. Light green: some fit this angle's audience and stage. Mint: proven. Concept IDs show where each one sits.</p></div>
<div class="tabs" role="tablist">{''.join(tabs)}</div>{''.join(panes) or "<p class='muted'>Needs ranked angles and labels.json.</p>"}</section>
<section><div class="card tint next-up"><div><span class="label">The data</span><p class="lead" style="margin:4px 0 0">The full grid, every angle crossed with every format and hook, is in cells.csv.</p></div><div class="btn-row"><a class="btn" href="../research/cells.csv" download>cells.csv</a><a class="btn" href="report.html">Research report</a></div></div></section>
</div>"""
    out = folder / "visuals" / "matrix.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(theme.page(f"{brand}: opportunity matrix", body, brand=brand, crumb="Opportunity matrix", progress=progress, extra_css=CSS,
                              script=SCRIPT, home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    return out


def angle_for(run_folder, concept: dict):
    """(angle row, rank, total, exact) for a concept: same audience, awareness, and desire; else same audience."""
    folder = Path(run_folder)
    p = folder / "research" / "angles.csv"
    if not p.exists() or not concept:
        return None
    ranked = scoring.rank_file(p)
    aud, aw, de = _low(concept.get("avatar") or concept.get("audience")), _low(concept.get("awareness")), _low(concept.get("desire"))
    for exact in (True, False):
        for i, r in enumerate(ranked):
            if _low(r["audience"]) == aud and (not exact or (r["awareness"] == aw and _low(r.get("desire")) == de)):
                return r, i + 1, len(ranked), exact
    return None


def why_html(run_folder, concept: dict, prefix: str = "") -> str:
    """'Why this angle': where it sits in the matrix and how its score was worked out."""
    hit = angle_for(run_folder, concept)
    if not hit:
        return ""
    r, rank, total, exact = hit
    near = "" if exact else " <span class='muted'>(closest angle for this audience)</span>"
    tags = ("<span class='pill untapped' style='background:#14151a;color:#cbf3d9;border-color:#14151a'>untapped</span> " if r["untapped"] else "")
    return (f"<div class='why-angle'><p style='margin:0'><b>Angle {_e(r['id'])}</b>{near}: {_e(r['audience'])} · {_e(r['awareness'])} aware · {_e(r['desire'])}. "
            f"{tags}Ranked <b>{rank} of {total}</b>, score <b>{r['score']:g}</b>.</p>"
            f"<p class='muted' style='margin:6px 0 0;font-size:13px'>{_e(scoring.line(r))}</p>"
            f"<p style='margin:6px 0 0;font-size:14px'><a href='{prefix}visuals/matrix.html'>See it in the matrix</a> · <a href='{prefix}visuals/scoring.html#angle-{_e(r['id'])}'>Every factor</a></p></div>")


def mini_html(run_folder, prefix: str = "") -> str:
    """A compact audience x awareness grid for the journey page."""
    folder = Path(run_folder)
    if not (folder / "research" / "angles.csv").exists():
        return ""
    d = data(folder)
    if not d["ranked"]:
        return ""
    head = "".join(f"<th>{_e(STAGE_LABEL[s])}</th>" for s in STAGES)
    rows = []
    for a in d["audiences"]:
        tds = []
        for s in STAGES:
            c = d["cells"][(a, s)]
            if not c["angles"]:
                tds.append("<td class='e'></td>")
                continue
            best = max(c["angles"], key=lambda r: r["score"])
            pick = any(x["chosen"] for x in c["concepts"])
            mark = (" ●" if pick else "") + (" new" if best["untapped"] else "")
            tds.append(f"<td style='{_shade(best['score'], d['top'])}' title='{_e(best['id'])}: {_e(best['angle'])}' class='{'pick' if pick else ''}'>"
                       f"<a href='{prefix}visuals/scoring.html#angle-{_e(best['id'])}'>{best['score']:g}<small>{_e(mark)}</small></a></td>")
        rows.append(f"<tr><th class='a'>{_e(a)}</th>{''.join(tds)}</tr>")
    return (f"<div class='minimx'><h2>Opportunity matrix <span>buyer group x awareness, best score per cell</span></h2>"
            f"<div class='mm-scroll'><table><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
            f"<p class='vall'><a href='{prefix}visuals/matrix.html'>The full matrix</a> · <a href='{prefix}visuals/scoring.html'>How each score is built</a> · ● the concept you picked · new = untapped</p></div>")


MINI_CSS = """
.minimx { margin-top: 40px; border-top: 1px solid var(--line); padding-top: 24px; }
.minimx h2 { font-family: var(--body); font-size: 15px; font-weight: 600; margin: 0 0 12px; letter-spacing: 0; text-transform: none; }
.minimx h2 span { color: var(--muted); font-weight: 400; margin-left: 6px; }
.mm-scroll { overflow-x: auto; }
.minimx table { border-collapse: separate; border-spacing: 4px; width: 100%; min-width: 560px; table-layout: fixed; }
.minimx th { font-size: 12px; color: var(--muted); font-weight: 600; text-align: left; padding: 2px 4px; }
.minimx th.a { color: var(--ink); font-size: 14px; font-weight: 500; width: 160px; }
.minimx td { border-radius: 10px; border: 1px solid var(--line); text-align: center; height: 44px; font-size: 15px; font-weight: 600; font-variant-numeric: tabular-nums; background: #fff; }
.minimx td.e { background: transparent; border-style: dashed; }
.minimx td.pick { outline: 2px solid var(--ink); outline-offset: 1px; }
.minimx td a { color: inherit; text-decoration: none; display: block; padding: 10px 4px; }
.minimx td small { font-size: 11px; font-weight: 600; margin-left: 2px; }
.why-angle { margin: 10px 0; padding: 12px 14px; border-radius: 14px; background: #fff; border: 1px solid var(--line); font-size: 14px; }
"""
