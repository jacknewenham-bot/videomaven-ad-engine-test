"""The video gallery: every video the run found and watched, with a player.

    python -m engine videos RUN   -> RUN/visuals/videos.html

Grouped by where each video came from (the `kind` in its findings.json: own ad,
competitor ad, outlier, reference, organic), then our own cuts. Each card plays
the video, shows the hook and strongest beat, and links to its findings. The
source video chosen at checkpoint 3b is marked.
"""

import json
from pathlib import Path

from . import findings as fnd
from . import media, theme
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e
KINDS = [("own", "Your own ads"), ("competitor", "Competitor ads"), ("outlier", "Organic outliers"), ("reference", "References"), ("organic", "Organic posts"), ("", "Other videos watched")]


def _kind(f: dict) -> str:
    k = str(f.get("kind", "")).lower()
    for key, _ in KINDS[:-1]:
        if key and key in k:
            return key
    return ""


def page(run_folder) -> str:
    folder = Path(run_folder)
    run = Run(folder)
    state = run._load()
    brand = state.get("brand", "")
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))
    items = fnd.load(folder)
    style = json.loads((folder / "style.json").read_text(encoding="utf-8")) if (folder / "style.json").exists() else {}
    primary_srcs = set((style.get("primary") or {}).get("sources", []))
    primary_ids = {media.find(folder, s) for s in primary_srcs} - {None}

    groups = {k: [] for k, _ in KINDS}
    for i in items:
        f = i["findings"]
        chosen = i["id"] in primary_ids
        tag = "<span class='pill teal'>The one we copy</span>" if chosen else ""
        meta = (f"<p style='margin:6px 0 0'><b>Hook:</b> {_e(f.get('hook_type', ''))}. <b>Strongest:</b> {_e(f.get('strongest_beat', ''))}</p>" if f.get("hook_type")
                else "<p class='muted' style='margin:6px 0 0'>Watched, findings not written yet.</p>")
        groups[_kind(f)].append(
            f"<div class='card{' sel' if chosen else ''}'>{media.player(folder, i['id'], 'visuals', caption=f.get('video') or i['id'], link=f.get('source', ''))}"
            f"<div style='display:flex;gap:8px;align-items:center;margin-top:10px'><span class='label'>{_e(i['id'])} · {_e(i['info'].get('seconds', ''))}s · {_e(i['info'].get('shots', ''))} shots</span>{tag}</div>"
            f"{meta}<p class='muted' style='margin:6px 0 0;font-size:14px'>{_e(f.get('picked_because', ''))}</p></div>")
    sections = []
    for k, label in KINDS:
        if groups[k]:
            sections.append(f"<section><div class='section-head'><h2>{label}</h2><p class='muted'>{len(groups[k])} watched</p></div><div class='vgrid'>{''.join(groups[k])}</div></section>")
    ours = media.cuts(folder)
    if ours:
        cards = "".join(f"<div class='card'>{media.cut_player(folder, rel, 'visuals', caption=label)}</div>" for rel, label in ours)
        sections.append(f"<section><div class='section-head'><h2>Our cuts</h2><p class='muted'>What came back. Checkpoint 5 plays each one next to its source.</p></div><div class='vgrid'>{cards}</div></section>")
    total = len(items)
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Videos</span><span class="pill">{total} watched</span>{f"<span class='pill'>{len(ours)} of ours</span>" if ours else ""}</div>
  <h1 data-enter="2">Every video in this run</h1>
  <p class="lead" data-enter="3">What the research found, what was watched, and what came back. Press play on any of them. The findings page says what each one taught us.</p>
</div></section>
<div class="wrap">
{''.join(sections) or "<section><div class='card tint'><p class='lead' style='margin:0'>No videos watched yet. They appear here as the research runs.</p></div></section>"}
<section><div class="card tint next-up"><div><span class="label">What they taught us</span><p class="lead" style="margin:4px 0 0">Hook types, beat order, pacing, and what to copy, across all of them.</p></div><div><a class="btn" href="findings.html">Open the findings</a></div></div></section>
</div>"""
    return theme.page(f"{brand}: videos", body, brand=brand, crumb="Videos", progress=progress, extra_css=media.CSS + ".card.sel{outline:2px solid var(--green);outline-offset:2px}", home="../journey.html", demo=run.is_demo())


def build(run_folder) -> Path:
    folder = Path(run_folder)
    (folder / "visuals").mkdir(exist_ok=True)
    out = folder / "visuals" / "videos.html"
    out.write_text(page(folder), encoding="utf-8")
    return out
