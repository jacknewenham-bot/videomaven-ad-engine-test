"""The opportunity matrix: the research laid out on the labels it measured.

    ./wma matrix RUN   -> visuals/matrix.html (also built by `score RUN` and `report RUN`)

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
    ("Evidence boost", "up to 1.5x: interviews and calls count fully, reviews and Reddit at half weight, plus complaint matches; never a penalty"),
    ("Repeat", "divided by 1 + ads already run on it"),
]


def steps_html() -> str:
    items = "".join(f"<li><b>{i}. {_e(t)}</b><span>{_e(x)}</span></li>" for i, (t, x) in enumerate(STEPS, 1))
    return f"<ol class='mech'>{items}</ol>"


def _shade(score: float, top: float) -> str:
    a = max(0.06, min(0.75, score / top * 0.75))
    return f"background:rgba(52,122,80,{a:.2f});" + ("color:#fff;" if a > 0.45 else "")


CELL_LEVELS = ["#8fd0a8", "#b3e3c5", "#cbf3d9", "#e0efda"]


def _level(r: dict, ranked: list) -> str:
    """Cell color: score bands when the scores run past 100, else split by rank into four bands."""
    top = ranked[0]["score"] if ranked else 0
    if top > 100:
        s = r["score"]
        return CELL_LEVELS[0 if s > 100 else 1 if s > 50 else 2 if s > 35 else 3]
    n = max(1, len(ranked))
    i = next((k for k, x in enumerate(ranked) if x["id"] == r["id"]), n - 1)
    return CELL_LEVELS[min(3, i * 4 // n)]


def _x(v) -> str:
    return f"{float(v):g}"


def working(r: dict) -> list:
    """The score's working as (what, value) rows, the same numbers scoring.py used."""
    rows = [(f"Opportunity: value {_x(r['value'])} of 5, confidence {_x(r['confidence'])}, demand {r['demand']}, competition {_x(r['competition'])}",
             _x(r["opportunity"])),
            (STAGE_LABEL.get(r["awareness"], r["awareness"]), "x " + (f"{r['awareness_w']:.2f}".rstrip("0") if r["awareness_w"] != 1 else "1.0")),
            ("Desire fit", "x " + _x(r["desire_fit"]))]
    if r["boost"] != 1:
        bits = []
        if r["buyer_mentions"]:
            bits.append(f"{r['buyer_mentions']} interview or call mention{'s' if r['buyer_mentions'] != 1 else ''}")
        if r.get("review_mentions"):
            bits.append(f"{r['review_mentions']} review or Reddit mention{'s' if r['review_mentions'] != 1 else ''}")
        if r["complaint_match"]:
            bits.append("a complaint match")
        rows.append((" and ".join(bits), "x " + _x(r["boost"])))
    if r["prior_div"] != 1:
        rows.append(("Run before", "/ " + _x(r["prior_div"])))
    rows.append(("Score", _x(r["score"])))
    return rows


def rows_html(rows: list, cls: str = "kv") -> str:
    return "".join(f"<div class='{cls}'><span>{_e(a)}</span><span>{_e(b)}</span></div>" for a, b in rows)


PLUS = ("<svg class='pm' aria-hidden='true' width='20' height='20' viewBox='0 0 20 20' fill='none' stroke='currentColor' stroke-width='2' "
        "stroke-linecap='round'><path d='M10 4v12M4 10h12'/></svg>")
ARROW = ("<svg aria-hidden='true' width='20' height='20' viewBox='0 0 20 20' fill='none' stroke='currentColor' stroke-width='2' "
         "stroke-linecap='round' stroke-linejoin='round'><path d='M4 10h12M11 5l5 5-5 5'/></svg>")

CLEAN_CSS = """
.wpanel{gap:32px}
.mxlead{display:flex;flex-direction:column;gap:16px}
.mxlead h1{margin:0;font-family:var(--display);font-weight:400;font-size:clamp(27px,3.05vw,39px);line-height:1.1;letter-spacing:-.02em;text-transform:uppercase}
.mxlead p{margin:0;max-width:38em;font-size:19px;line-height:1.5;text-wrap:pretty}
.split{margin-top:32px;display:flex;flex-wrap:wrap;align-items:flex-start;gap:32px}
.split>.l{flex:999 1 520px;min-width:0;display:flex;flex-direction:column;gap:14px}
.hmwrap{position:relative;overflow-x:auto;margin:-6px;padding:2px}
.hm{width:100%;min-width:500px;table-layout:fixed;border-collapse:separate;border-spacing:6px}
.hm th{background:none;text-transform:none;letter-spacing:0;border:0}
.hm thead th{width:16%;padding:0 0 6px;text-align:center;font-size:14px;line-height:1.25;font-weight:500;color:var(--muted)}
.hm thead th:first-child{width:20%;padding:0}
.hm tbody th{padding:0 8px 0 0;text-align:left;font-size:16px;line-height:1.25;font-weight:600}
.hm td{padding:0;border:0;background:none}
.hm tbody th{vertical-align:middle}
.hm .blank{box-sizing:border-box;height:72px;border-radius:14px;background:rgba(20,21,26,.035)}
.cell{display:flex;flex-direction:column;align-items:center;justify-content:center;width:100%;height:72px;box-sizing:border-box;padding:0;border:0;border-radius:14px;color:var(--ink);font:inherit;cursor:pointer}
.cell:hover{filter:brightness(.96)}
.cell[aria-pressed=true]{box-shadow:inset 0 0 0 3px var(--ink)}
.cell .n{font-size:21px;line-height:1.2;font-weight:600;font-variant-numeric:tabular-nums}
.cell .t{font-size:14px;line-height:1.3}
.note{margin:0;font-size:15px;color:var(--muted)}
.detail{flex:1 1 290px;min-width:0;box-sizing:border-box;padding:24px;border-radius:24px;background:var(--mint);display:flex;flex-direction:column;gap:16px}
.js .detail[data-off]{display:none}
.detail .head{display:flex;flex-direction:column;gap:6px}
.detail .where{font-size:15px}
.detail .ttl{font-size:23px;line-height:1.25;font-weight:600;letter-spacing:-.02em}
.detail .sc{display:flex;align-items:baseline;gap:10px;font-size:16px}
.detail .sc b{font-size:40px;line-height:1.1;font-weight:600;letter-spacing:-.03em}
.detail .flag{font-size:16px;font-weight:600}
.kv{display:flex;justify-content:space-between;gap:20px;padding:9px 0;border-top:1px solid rgba(20,21,26,.14);font-size:16px}
.kv span:first-child{color:var(--muted)}
.kv span:last-child{font-weight:500;text-align:right}
.wk{display:flex;justify-content:space-between;gap:16px;padding:7px 0;font-size:15px;line-height:1.4}
.wk span:last-child{flex:none;font-weight:600}
.detail summary,.cpanel summary{display:flex;align-items:center;justify-content:space-between;min-height:44px;border-top:1px solid rgba(20,21,26,.14);cursor:pointer;list-style:none;font-size:16px;font-weight:600}
summary::-webkit-details-marker{display:none}
summary .pm{transition:transform .2s;flex:none}details[open]>summary .pm{transform:rotate(45deg)}
@media (prefers-reduced-motion:reduce){summary .pm{transition:none}}
.golink{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 18px;border-radius:16px;background:var(--ink);color:var(--paper)!important;text-decoration:none}
.golink:hover{color:var(--mint)!important}
.golink svg{width:20px;height:20px;flex:none}
.golink span span{display:block}
.golink .k{font-size:15px;color:var(--mint)}
.golink .v{font-size:16px;line-height:1.35;font-weight:600}
.more{margin-top:40px}
.more>details{border-top:1px solid rgba(20,21,26,.16)}
.more>details:last-of-type{border-bottom:1px solid rgba(20,21,26,.16)}
.more>details>summary{display:flex;align-items:center;justify-content:space-between;gap:20px;min-height:64px;cursor:pointer;list-style:none;font-size:19px;font-weight:600}
.more .in{padding:0 0 28px;display:flex;flex-direction:column;gap:14px}
.steps{margin:0;padding:0;list-style:none}
.steps li{display:flex;flex-wrap:wrap;gap:2px 32px;padding:12px 0;font-size:16px}
.steps li b{flex:1 1 200px;font-weight:600}
.steps li span{flex:3 1 300px;color:var(--muted)}
.more a{font-size:16px;text-underline-offset:4px}
.fhsel{display:flex;flex-wrap:wrap;gap:8px}
.fhsel button{font:600 15px var(--font);min-height:44px;border:0;background:rgba(20,21,26,.06);color:var(--ink);border-radius:999px;padding:8px 16px;cursor:pointer}
.fhsel button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
.js .fhpane[data-off]{display:none}
.fhpane p{margin:0 0 8px;font-size:15px;color:var(--muted)}
.fh{width:100%;border-collapse:separate;border-spacing:4px;min-width:640px}
.fh th{font-size:14px;color:var(--muted);font-weight:500;text-align:center;padding:4px}
.fh th.f{color:var(--ink);font-weight:600;text-align:left;white-space:nowrap}
.fh td{text-align:center;border-radius:10px;padding:10px 4px;font-size:15px;background:rgba(20,21,26,.035);font-variant-numeric:tabular-nums}
.fh td.zero{color:rgba(20,21,26,.35)}
.fh td.fit{background:#e0efda}
.fh td.proven{background:var(--mint);font-weight:600}
.fh td .cpt{display:block;font-size:14px;font-weight:600}
.scroll-x{overflow-x:auto}
"""

CLEAN_JS = """
(function(){document.documentElement.classList.add('js');
function group(btnSel,paneSel,key){var bs=[].slice.call(document.querySelectorAll(btnSel)),ps=[].slice.call(document.querySelectorAll(paneSel));
 function show(id){bs.forEach(function(b){b.setAttribute('aria-pressed',b.dataset[key]===id?'true':'false')});
  ps.forEach(function(p){if(p.dataset[key]===id)p.removeAttribute('data-off');else p.setAttribute('data-off','')});}
 bs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset[key]);
  if(key==='cell'&&innerWidth<760){var p=document.querySelector('.detail[data-cell="'+b.dataset.cell+'"]');if(p)p.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}})});
 var on=bs.filter(function(b){return b.getAttribute('aria-pressed')==='true'})[0]||bs[0];if(on)show(on.dataset[key]);}
group('.cell','.detail','cell');group('.fhsel button','.fhpane','pane');})();
"""


def _detail(d: dict, key: str, a: str, s: str, c: dict, rank_of: dict, n: int, concept_href: str, first: bool) -> str:
    where = f"{a}, {STAGE_LABEL[s].lower()}"
    vids = len(c["videos"])
    vtxt = f"{vids}" + (f", {len(c['screened'])} proven" if c["screened"] else "")
    con = next((x for x in c["concepts"] if x.get("chosen")), None) or (c["concepts"][0] if c["concepts"] else None)
    link = ""
    if con:
        cs = f", {con['total']} out of 100" if con.get("total") is not None else ""
        link = (f"<a class='golink' href='{concept_href}'><span><span class='k'>{_e(con['id'])}{_e(cs)}</span>"
                f"<span class='v'>{_e(con.get('title') or 'See the concept')}</span></span>{ARROW}</a>")
    off = "" if first else " data-off"
    label = f"data-comment='cell:{_e(a)}|{s}' data-comment-label='{_e(a)}, {s} aware'"
    if not c["angles"]:
        return (f"<section class='detail' data-cell='{key}'{off} {label}><div class='head'><span class='where'>{_e(where)}</span>"
                f"<span class='ttl'>No angle ranked here yet</span><span class='flag'>Reviewed videos sit in this cell.</span></div>"
                f"<div>{rows_html([('Videos reviewed', vtxt)])}</div>{link}</section>")
    r = max(c["angles"], key=lambda x: x["score"])
    dem = str(r["demand"])
    if r.get("google_volume") is not None:
        dem += f" ({int(r['google_volume']):,} searches, Reddit {int(r['reddit_score'] or 0):,})"
    rows = [("Desire", r["desire"] or ""), ("Demand", dem), ("Raised in interviews or calls", str(r["buyer_mentions"])), ("Raised in reviews or Reddit", str(r.get("review_mentions", 0))),
            ("Advertisers on it", str(r["advertisers"])), ("Videos reviewed", vtxt)]
    others = [x for x in c["angles"] if x is not r]
    if others:
        rows.append(("Also in this cell", ", ".join(f"{x['id']} ({x['score']:g})" for x in others)))
    flag = "<span class='flag'>Untapped: no buyers, advertisers, or past ads on it yet.</span>" if r["untapped"] else ""
    if r["score"] > 100:
        flag += f"<span class='flag'>Over 100 because buyer evidence boosted it x{r['boost']:g}. Scores aren't capped.</span>"
    return (f"<section class='detail' data-cell='{key}'{off} {label}><div class='head'><span class='where'>{_e(where)}</span>"
            f"<span class='ttl'>{_e(r['angle'])}</span><span class='sc'><b>{r['score']:g}</b><span>Ranked {rank_of[r['id']]} of {n}</span></span>{flag}</div>"
            f"<div>{rows_html(rows)}</div>"
            f"<details><summary>See the working{PLUS}</summary>{rows_html(working(r), 'wk')}"
            f"<a href='scoring.html#angle-{_e(r['id'])}'>Every factor for {_e(r['id'])}</a></details>{link}</section>")


def page(run_folder) -> Path:
    folder = Path(run_folder)
    run = Run(folder)
    brand = run._load().get("brand", "")
    d = data(folder)
    ranked = d["ranked"]
    rank_of = {r["id"]: i + 1 for i, r in enumerate(ranked)}
    titles = {c.get("id"): c.get("title") or c.get("hook_line") or "" for c in _concepts(folder)}
    for c in d["cells"].values():
        for x in c["concepts"]:
            x["title"] = titles.get(x["id"], "")
    concept_href = "../reviews/cp3.html" if (folder / "proposals" / "cp3.json").exists() else "scorecard.html"
    best = ranked[0] if ranked else None
    best_key = None
    head = "".join(f"<th scope='col'>{_e(STAGE_LABEL[s]).replace(' ', '<br>', 1) if s != 'unaware' else 'Unaware'}</th>" for s in STAGES)
    rows, panels = [], []
    filled = total = 0
    for ai, a in enumerate(d["audiences"]):
        tds = []
        for si, s in enumerate(STAGES):
            total += 1
            c = d["cells"][(a, s)]
            if not c["angles"] and not c["videos"]:
                tds.append("<td><div class='blank'><span class='vh'>No angle yet</span></div></td>")
                continue
            filled += 1
            key = f"c{ai}-{si}"
            con = [x["id"] for x in c["concepts"]]
            if c["angles"]:
                r = max(c["angles"], key=lambda x: x["score"])
                bg, num = _level(r, ranked), f"{r['score']:g}"
                tag = con[0] if con else ("Untapped" if r["untapped"] else "")
                if best and r["id"] == best["id"]:
                    best_key = key
            else:
                bg, num, tag = CELL_LEVELS[3], "Video", (con[0] if con else "")
            tds.append(f"<td><button type='button' class='cell' data-cell='{key}' aria-pressed='false' style='background:{bg}' "
                       f"aria-label='{_e(a)}, {_e(STAGE_LABEL[s].lower())}: {_e(num)}'><span class='n'>{_e(num)}</span>"
                       f"{f'<span class=t>{_e(tag)}</span>' if tag else ''}</button></td>")
            panels.append((key, a, s, c))
        rows.append(f"<tr><th scope='row'>{_e(a)}</th>{''.join(tds)}</tr>")
    first = best_key or (panels[0][0] if panels else None)
    table = "".join(rows).replace(f"data-cell='{first}' aria-pressed='false'", f"data-cell='{first}' aria-pressed='true'") if first else "".join(rows)
    detail = "".join(_detail(d, k, a, s, c, rank_of, len(ranked), concept_href, k == first) for k, a, s, c in panels)
    cids = sorted({x["id"] for c in d["cells"].values() for x in c["concepts"]})
    cnote = f" {cids[0]} to {cids[-1]} are the concepts aimed at that cell." if len(cids) > 1 else (f" {cids[0]} is the concept aimed at that cell." if cids else "")
    lead = (f"Start with {best['audience'].lower()}, {STAGE_LABEL[best['awareness']].lower()}. Darker green is a stronger score. Click one to see why."
            if best else "No angles are ranked yet. They show up here at the Rank angles step in Strategy, once the research is in.")
    # format x hook
    sel, panes = [], []
    for i, g in enumerate(d["grids"]):
        r = g["angle"]
        sel.append(f"<button type='button' data-pane='g{i}' aria-pressed='{'true' if i == 0 else 'false'}'>{i + 1}. {_e(r['angle'])}</button>")
        hh = "".join(f"<th scope='col'>{_e(h)}</th>" for h in d["hooks"])
        body = []
        for f in d["formats"]:
            tds = []
            for h in d["hooks"]:
                c = g["cells"][(f, h)]
                cls = "proven" if c["proven"] else ("fit" if c["fit"] else ("zero" if not c["used"] else ""))
                title = f"{c['used']} reviewed video(s) use this; {len(c['fit'])} for this audience and stage" + (f"; proven: {', '.join(c['proven'])}" if c["proven"] else "")
                cpt = f"<span class='cpt'>{_e(' '.join(c['concepts']))}</span>" if c["concepts"] else ""
                tds.append(f"<td class='{cls}' title='{_e(title)}' data-comment='fh:{_e(r['id'])}|{_e(f)}|{_e(h)}' data-comment-label='{_e(r['id'])}: {_e(f)} x {_e(h)}'>{c['used'] or '0'}{cpt}</td>")
            body.append(f"<tr><th scope='row' class='f'>{_e(f)}</th>{''.join(tds)}</tr>")
        panes.append(f"<div class='fhpane' data-pane='g{i}'{'' if i == 0 else ' data-off'}><p>{_e(r['audience'])}, {_e(STAGE_LABEL[r['awareness']].lower())}, {_e(r['desire'])}, score {r['score']:g}</p>"
                     f"<div class='scroll-x'><table class='fh'><thead><tr><th></th>{hh}</tr></thead><tbody>{''.join(body)}</tbody></table></div></div>")
    fh = (f"<p class='note'>How many reviewed videos use each format and hook together. Light green: some fit this angle's buyer group and stage. "
          f"Mint: a screened video proves it. Concept IDs show where each one sits.</p><div class='fhsel'>{''.join(sel)}</div>{''.join(panes)}"
          if panes else "<p class='note'>This fills in once angles are ranked and labels.json lists formats and hooks.</p>")
    steps = "".join(f"<li><b>{i}. {_e(t)}</b><span>{_e(x)}</span></li>" for i, (t, x) in enumerate(STEPS_PLAIN, 1))
    rank_link = "<a href='rank.html'>The rank angles stage</a>" if (folder / "visuals" / "rank.html").exists() else ""
    data_links = ("<p class='note'>The full grid, every angle crossed with every format and hook, is in cells.csv.</p><a href='../research/cells.csv' download>Download cells.csv</a>"
                  if (folder / "research" / "cells.csv").exists() else "<p class='note'>The full grid arrives with the research report.</p>")
    grid = f"""<div class="split">
<div class="l"><div class="hmwrap"><table class="hm"><thead><tr><th scope="col"><span class="vh">Buyer group</span></th>{head}</tr></thead><tbody>{table or "<tr><td colspan='6'><div class='blank'></div></td></tr>"}</tbody></table></div>
<p class="note">{filled} of {total} cells are filled. Blank cells are gaps nobody has worked yet.{_e(cnote)}</p></div>
<div aria-live="polite" aria-label="Selected cell" style="flex:1 1 290px;min-width:0;display:flex;flex-direction:column;gap:16px">{detail}</div>
</div>""" if panels else ""
    body = f"""
<div class="mxlead"><h1>Where the opportunities are</h1><p>{_e(lead)}</p></div>
{grid}
<div class="more">
<details><summary>How every score is worked out{PLUS}</summary><div class="in"><ol class="steps">{steps}</ol><p class="note">{_e(scoring.OVER_100)}</p><a href="scoring.html">How each score is built, factor by factor</a></div></details>
<details><summary>Format x hook, for the top angles{PLUS}</summary><div class="in">{fh}</div></details>
<details><summary>The data behind it{PLUS}</summary><div class="in">{data_links}<a href="report.html">Research report</a>{rank_link}</div></details>
</div>"""
    out = folder / "visuals" / "matrix.html"
    out.parent.mkdir(exist_ok=True)
    theme.write(out, theme.page(f"{brand}: opportunity matrix", body, brand=brand, crumb="Opportunity matrix", extra_css=CLEAN_CSS,
                              script=CLEAN_JS, home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    return out


STEPS_PLAIN = [
    ("Demand", "70% Google searches and 30% Reddit, on a log scale, per buyer group."),
    ("Opportunity", "100 x value/5 x confidence x (0.70 + 0.30 x demand). 6% off with 3 or more advertisers."),
    ("Awareness and desire fit", "Problem 1.00, solution 0.95, product 0.62, unaware 0.54, most aware 0.36. Then times desire fit."),
    ("Evidence boost", "Up to 1.5x. Interviews and calls count fully, reviews and Reddit at half weight, plus complaint matches. Never a penalty."),
    ("Repeat", "Divided by 1 + ads already run on it."),
]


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
            mark = (" new" if best["untapped"] else "")
            tds.append(f"<td style='background:{_level(best, d['ranked'])}' title='{_e(best['id'])}: {_e(best['angle'])}' class='{'pick' if pick else ''}'>"
                       f"<a href='{prefix}visuals/scoring.html#angle-{_e(best['id'])}'>{best['score']:g}<small>{_e(mark)}</small></a></td>")
        rows.append(f"<tr><th class='a'>{_e(a)}</th>{''.join(tds)}</tr>")
    return (f"<div class='minimx'><h2>Opportunity matrix <span>buyer group x awareness, best score per cell</span></h2>"
            f"<div class='mm-scroll'><table><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
            f"<p class='vall'>A dark ring marks the concept you picked. New means untapped. Open the full matrix to see why each cell scored what it did.</p></div>")


MINI_CSS = """
.minimx { margin-top: 0; border-top: 1px solid var(--line); padding-top: 24px; }
.minimx h2 { font-family: var(--body); font-size: 15px; font-weight: 600; margin: 0 0 12px; letter-spacing: 0; text-transform: none; }
.minimx h2 span { color: var(--muted); font-weight: 400; margin-left: 6px; }
.mm-scroll { overflow-x: auto; }
.minimx table { border-collapse: separate; border-spacing: 4px; width: 100%; min-width: 560px; table-layout: fixed; }
.minimx th { font-size: 14px; color: var(--muted); font-weight: 600; text-align: left; padding: 2px 4px; }
.minimx th.a { color: var(--ink); font-size: 14px; font-weight: 500; width: 160px; }
.minimx td { border-radius: 10px; border: 0; text-align: center; height: 44px; font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
.minimx td.e { background: rgba(20,21,26,.035); }
.minimx td.pick { box-shadow: inset 0 0 0 3px var(--ink); }
.minimx td a { color: inherit; text-decoration: none; display: block; padding: 10px 4px; }
.minimx td small { font-size: 14px; font-weight: 600; margin-left: 2px; }
.why-angle { margin: 10px 0; padding: 12px 0; border-top: 1px solid var(--line); font-size: 15px; }
"""
