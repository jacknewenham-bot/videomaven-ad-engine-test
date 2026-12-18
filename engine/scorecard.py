"""The concept scorecard: judge each concept before anyone makes a video.

    python -m engine scorecard RUN   -> research/scorecard.csv and visuals/scorecard.html

Eight criteria, each 0 to 4. Six are measured from the run; two are judged by Claude,
with a reason, in RUN/scorecard.json: {"C1": {"proof": 3, "proof_why": "...", "hook": 3, "hook_why": "..."}}.

  measured  Ranked angle    where its angle placed in the ranking (top third 4, middle 2, bottom 1, unranked 0)
  measured  Buyer words     the hook or angle uses a phrase buyers actually said (4) or not (1)
  measured  Reference       a screened video shares all six labels (4), five of six (2), none (0)
  measured  Can be made     fits what production.json says we can make (4) or not (0)
  measured  Distinct        not a variation of another concept (4) or a variation (1)
  measured  Fresh           untapped angle (4), new to the brand (2), already run (1)
  judged    Proof           the proof can be shown on screen, specific and checkable
  judged    Hook            the first three seconds land with sound off

Total = points / 32 x 100. 70 or more: ready for a video. 55 to 69: fix the weak rows first.
Below 55: don't make it yet. One-shot videos often look rough; the scorecard says whether the
concept underneath is worth fixing the execution for.
"""

import csv
import json
import re
from pathlib import Path

from . import diversity, production, scoring, theme, videoreview
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e
CRITERIA = [
    ("ranked", "Ranked angle", "measured", "Where its angle placed in the ranking"),
    ("words", "Buyer words", "measured", "Uses a phrase buyers actually said"),
    ("reference", "Reference", "measured", "A screened video shares all six labels"),
    ("feasible", "Can be made", "measured", "Fits what we can produce"),
    ("distinct", "Distinct", "measured", "Not a variation of another concept"),
    ("fresh", "Fresh", "measured", "Untapped or new to the brand"),
    ("proof", "Proof", "judged", "Proof can be shown on screen, specific and checkable"),
    ("hook", "Hook", "judged", "First three seconds land with sound off"),
]
READY, FIX = 70, 55


def _low(v):
    return str(v or "").strip().lower()


def _buyer_phrases(folder: Path) -> list:
    out = []
    for name, col in (("listening.csv", "phrase"), ("own-reviews.csv", "phrase"), ("reviews.csv", "phrase")):
        p = folder / "research" / name
        if p.exists():
            with p.open(newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r.get(col):
                        out.append(r[col])
    from . import findings as fnd
    for i in fnd.load(folder):
        out += list(i["findings"].get("buyer_words") or [])
    return [p for p in {p.strip().lower() for p in out} if len(p.split()) >= 2]


def _words(text: str) -> set:
    return set(re.findall(r"[a-z']{3,}", text.lower()))


def evaluate(run_folder) -> list:
    folder = Path(run_folder)
    cpath = folder / "concepts.json"
    if not cpath.exists():
        return []
    concepts = json.loads(cpath.read_text(encoding="utf-8"))
    concepts = concepts.get("concepts", concepts) if isinstance(concepts, dict) else concepts
    judged = json.loads((folder / "scorecard.json").read_text(encoding="utf-8")) if (folder / "scorecard.json").exists() else {}
    ranked = scoring.rank_file(folder / "research" / "angles.csv") if (folder / "research" / "angles.csv").exists() else []
    reviews = videoreview.load(folder)
    try:
        first = (videoreview.taxonomy(folder).get("niche") or [""])[0]
        niche = _low(first.get("name") if isinstance(first, dict) else first)
    except (FileNotFoundError, ValueError):
        niche = ""
    phrases = _buyer_phrases(folder)
    prof = production.load(folder / "production.json") if (folder / "production.json").exists() else None
    feas = {f["id"]: f for f in production.feasible(concepts, prof)} if prof else {}
    var_ids = {v["id"] for v in diversity.check(concepts)["variations"]}
    out = []
    for c in concepts:
        cid = c.get("id")
        aud, aw, de = _low(c.get("avatar") or c.get("audience")), _low(c.get("awareness")), _low(c.get("desire"))
        # ranked angle: same audience, awareness, desire; else same audience
        match = next((i for i, r in enumerate(ranked) if _low(r["audience"]) == aud and r["awareness"] == aw and _low(r.get("desire")) == de), None)
        exact = match is not None
        if match is None:
            match = next((i for i, r in enumerate(ranked) if _low(r["audience"]) == aud), None)
        if match is None:
            ranked_pts, ranked_why, angle = 0, "no ranked angle for this audience", None
        else:
            angle = ranked[match]
            third = (match + 1) / max(len(ranked), 1)
            ranked_pts = 4 if third <= 1 / 3 else (2 if third <= 2 / 3 else 1)
            ranked_why = (f"{angle['id']} ranked {match + 1} of {len(ranked)} (score {angle['score']:g})" if exact
                          else f"no angle with this awareness and desire; closest for this audience, {angle['id']}, ranked {match + 1} of {len(ranked)}")
            if not exact:
                ranked_pts = max(0, ranked_pts - 1)
        text = " ".join([str(c.get("angle", "")), str(c.get("hook_line", "")), *[str(v) for v in c.get("variations", [])]]).lower()
        hit = next((p for p in phrases if p in text or (len(_words(p)) >= 2 and _words(p) <= _words(text))), None)
        words_pts, words_why = (4, f"uses \"{hit}\"") if hit else (1, "no buyer phrase in the hook or angle")
        key = (_low(c.get("niche") or niche), aud, aw, de, _low(c.get("format")), _low(c.get("hook")))
        six = [r for r in reviews if r["review"] and tuple(_low(((r["review"].get("labels") or {}).get(k) or {}).get("value")) for k in videoreview.LABELS) == key]
        five = [r for r in reviews if r["review"] and sum(a == b for a, b in zip(tuple(_low(((r["review"].get("labels") or {}).get(k) or {}).get("value")) for k in videoreview.LABELS), key)) == 5]
        scr = [r["id"] for r in six if r["screened"]]
        if scr:
            ref_pts, ref_why = 4, f"screened: {' '.join(scr)}"
        elif six or five:
            ref_pts, ref_why = 2, f"close: {' '.join(r['id'] for r in (six or five))}, not a full screened match"
        else:
            ref_pts, ref_why = 0, "no reference video matches"
        f = feas.get(cid)
        feas_pts, feas_why = (4, "fits production") if (f is None or f["ok"]) else (0, "needs " + ", ".join(f["missing"]))
        if f is None and not prof:
            feas_why = "no production.json yet"
        dist_pts, dist_why = (1, "a variation of another concept") if cid in var_ids else (4, "distinct")
        if angle is None:
            fresh_pts, fresh_why = 2, "no angle to check"
        elif angle["untapped"]:
            fresh_pts, fresh_why = 4, "untapped: no buyers or rivals yet"
        elif angle["prior"]:
            fresh_pts, fresh_why = 1, f"brand already ran it {angle['prior']}x"
        else:
            fresh_pts, fresh_why = 2, "new to the brand"
        j = judged.get(cid, {})
        rows = {"ranked": (ranked_pts, ranked_why), "words": (words_pts, words_why), "reference": (ref_pts, ref_why),
                "feasible": (feas_pts, feas_why), "distinct": (dist_pts, dist_why), "fresh": (fresh_pts, fresh_why)}
        missing_judgement = []
        for k in ("proof", "hook"):
            if k in j:
                v = max(0.0, min(4.0, float(j[k])))
                rows[k] = (v, j.get(f"{k}_why") or "no reason given")
            else:
                rows[k] = (0, "not judged yet: Claude writes it to scorecard.json")
                missing_judgement.append(k)
        total = round(sum(v for v, _ in rows.values()) / 32 * 100)
        verdict = "Ready for a video" if total >= READY else ("Fix the weak rows first" if total >= FIX else "Don't make it yet")
        out.append({"id": cid, "angle": c.get("angle", ""), "total": total, "verdict": verdict, "rows": rows, "missing": missing_judgement})
    out.sort(key=lambda r: r["total"], reverse=True)
    return out


CSS = """
.sc-grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr))}
.sc-card{display:flex;flex-direction:column;gap:12px}
.sc-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.sc-top>div:first-child{flex:1;min-width:0}
.sc-top>div:last-child{flex-shrink:0;display:flex;flex-direction:column;align-items:flex-end;gap:6px}
.sc-card{position:relative}
.sc-card>.cm-btn{top:auto;bottom:12px}
.sc-top b{font-size:40px;line-height:1;font-variant-numeric:tabular-nums}
.verdict{font-size:13px;font-weight:600;border-radius:999px;padding:4px 12px;white-space:nowrap}
.v-ready{background:var(--mint)} .v-fix{background:#fdf0c9} .v-no{background:#fbe0d4}
.crit{display:grid;grid-template-columns:118px 1fr 34px;gap:10px;align-items:center;font-size:14px}
.crit .bar{height:8px;border-radius:999px;background:rgba(20,21,26,.08);overflow:hidden}
.crit .bar i{display:block;height:100%;background:var(--green)}
.crit .bar i.low{background:#c9693d}
.crit .why{grid-column:1/-1;margin:-6px 0 4px;font-size:12px;color:var(--muted)}
.crit .tag{font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);display:block}
"""


def page(run_folder, cards: list) -> Path:
    folder = Path(run_folder)
    run = Run(folder)
    brand = run._load().get("brand", "")
    st = [s for _, s in run.status()]
    progress = (sum(1 for s in st if s in (DONE, APPROVED)), sum(1 for s in st if s != SKIPPED))
    html = []
    for c in cards:
        cls = "v-ready" if c["total"] >= READY else ("v-fix" if c["total"] >= FIX else "v-no")
        crit = []
        for key, label, kind, _ in CRITERIA:
            v, why = c["rows"][key]
            crit.append(f"<div class='crit'><span>{_e(label)}<span class='tag'>{kind}</span></span><span class='bar'><i class='{'low' if v < 2 else ''}' style='width:{max(3, v / 4 * 100):.0f}%'></i></span><b>{v:g}</b><span class='why'>{_e(why)}</span></div>")
        html.append(f"<div class='card sc-card' data-comment='concept:{_e(c['id'])}' data-comment-label='Concept {_e(c['id'])}'><div class='sc-top'><div><span class='label'>{_e(c['id'])}</span>"
                    f"<h3 style='margin:4px 0 0'>{_e(c['angle'])}</h3></div><div><b>{c['total']}</b><span class='verdict {cls}'>{_e(c['verdict'])}</span></div></div>{''.join(crit)}</div>")
    legend = "".join(f"<li><b>{_e(l)}</b> ({k}): {_e(d)}</li>" for _, l, k, d in CRITERIA)
    links = [(h, t) for h, t in (("../reviews/cp3.html", "Pick one concept (checkpoint 3)"), ("shortlist.html", "The shortlist stage"), ("matrix.html", "Opportunity matrix"))
             if (folder / "visuals" / h).resolve().exists()]
    more = ("<section><p class='btn-row'>" + "".join(f"<a class='btn' href='{h}'>{t}</a>" for h, t in links) + "</p></section>") if links else ""
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Concept scorecard</span><span class="pill">{len(cards)} concepts</span></div>
  <h1 data-enter="2">Is the concept worth making?</h1>
  <p class="lead" data-enter="3">Each concept is scored on eight things before any video exists. 70 or more is ready; 55 to 69, fix the weak rows first; below 55, don't make it yet. A rough first video doesn't mean a bad concept, and this is how you tell.</p>
</div></section>
<div class="wrap">
<section><div class="sc-grid">{''.join(html) or "<p class='muted'>No concepts yet.</p>"}</div></section>
<section><div class="section-head"><h2>What each row means</h2><p class="muted">Measured rows come from the run's files. Judged rows are Claude's call, with its reason. Each is 0 to 4.</p></div><ul>{legend}</ul></section>
{more}
</div>"""
    out = folder / "visuals" / "scorecard.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(theme.page(f"{brand}: concept scorecard", body, brand=brand, crumb="Concept scorecard", progress=progress, extra_css=CSS,
                              home="../journey.html", demo=run.is_demo()), encoding="utf-8")
    with (folder / "research" / "scorecard.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "total", "verdict"] + [k for k, *_ in CRITERIA] + [f"{k}_why" for k, *_ in CRITERIA])
        for c in cards:
            w.writerow([c["id"], c["total"], c["verdict"]] + [c["rows"][k][0] for k, *_ in CRITERIA] + [c["rows"][k][1] for k, *_ in CRITERIA])
    return out


def build(run_folder) -> dict:
    cards = evaluate(run_folder)
    out = page(run_folder, cards)
    return {"cards": cards, "page": out}
