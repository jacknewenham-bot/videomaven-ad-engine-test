"""A visual summary page for every stage, so a run is never just text after text.

After each stage, Claude writes RUN/visuals/<stage>.json and runs
`python -m engine visual RUN <stage>` (or `done`, which builds it too).
Checkpoints get one automatically when the decision is recorded.

Data format (every key except "headline" is optional):
{
  "headline": "The one thing to know from this stage",
  "flow": [
    {"label": "Went in", "items": ["412 competitor reviews", "3 named competitors"]},
    {"label": "What happened", "items": ["Kept 1 and 2 stars", "Grouped into themes"]},
    {"label": "Came out", "items": ["6 complaint themes"]}
  ],
  "stats": [{"label": "Reviews read", "value": "412"}],
  "chart": {"title": "Complaints by theme", "unit": "reviews",
            "bars": [{"label": "Stale beans", "value": 88, "highlight": true}]},
  "choices": [{"choice": "Kept stale beans as the lead theme", "why": "Most mentions and we can prove the fix",
               "instead_of": "Price"}],
  "table": {"title": "Top themes", "columns": ["Theme", "Quote"], "rows": [["Stale", "tastes flat"]]},
  "media": [{"url": "https://...", "caption": "Outlier video, 6x median"}],
  "next": "What this feeds into"
}
"""

import html
import json
from pathlib import Path

from . import theme
from .run import APPROVED, DONE, REJECTED, SKIPPED, Run
from .stages import BY_ID, PHASES, STAGES

FLOW_LABELS = ("Went in", "What happened", "Came out")


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)




def _phase_strip(stage) -> str:
    idx = PHASES.index(stage.phase)
    out = []
    for i, ph in enumerate(PHASES):
        cls = "now" if i == idx else ("done" if i < idx else "")
        from .journey import phase_id
        out.append(f"<a class='{cls}' href='../journey.html#{phase_id(ph)}'>{_e(ph)}</a>")
    return "<div class='phases'>" + "".join(out) + "</div>"


def _flow(flow) -> str:
    boxes = []
    for i, step in enumerate(flow):
        cls = "step out" if i == len(flow) - 1 else "step"
        items = "".join(f"<li>{_e(x)}</li>" for x in step.get("items", []))
        boxes.append(f"<div class='{cls}'><b>{_e(step.get('label', FLOW_LABELS[min(i, 2)]))}</b><ul>{items}</ul></div>")
    return "<div class='flow'>" + "".join(boxes) + "</div>"


def _chart(chart) -> str:
    bars = chart.get("bars", [])
    top = max([float(b.get("value") or 0) for b in bars] or [1]) or 1
    unit = chart.get("unit", "")
    rows = "".join(
        f"<div class='row{' h' if b.get('highlight') else ''}'><span>{_e(b.get('label'))}</span>"
        f"<i><b style='--w:{max(2, round(100 * float(b.get('value') or 0) / top))}%'></b></i>"
        f"<em>{_e(b.get('value'))}{(' ' + _e(unit)) if unit else ''}</em></div>"
        for b in bars
    )
    title = f"<p class='muted'>{_e(chart.get('title'))}. The highlighted bars are what we took forward.</p>" if chart.get("title") else ""
    return f"{title}<div class='bars' role='img' aria-label='{_e(chart.get('title', 'chart'))}'>{rows}</div>"


def _choices(choices) -> str:
    cards = []
    for c in choices:
        alt = f"<p class='muted' style='margin:6px 0 0;font-size:14px'>Instead of: {_e(c.get('instead_of'))}</p>" if c.get("instead_of") else ""
        by = f" <span class='muted' style='font-weight:400'>· {_e(c.get('by'))}</span>" if c.get("by") else ""
        cards.append(f"<div class='card'><h3>{_e(c.get('choice'))}{by}</h3><p style='margin:0'>{_e(c.get('why'))}</p>{alt}</div>")
    return "<div class='grid c2 consider'>" + "".join(cards) + "</div>"


def _table(t) -> str:
    head = "".join(f"<th>{_e(c)}</th>" for c in t.get("columns", []))
    rows = "".join("<tr>" + "".join(f"<td>{_e(x)}</td>" for x in r) + "</tr>" for r in t.get("rows", []))
    title = f"<p class='muted'>{_e(t.get('title'))}</p>" if t.get("title") else ""
    return f"{title}<div class='scroll'><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>"


def _media(media, folder=None) -> str:
    from . import media as md
    out = []
    for i, m in enumerate(media, start=1):
        url = str(m.get("url", ""))
        w = str(m.get("watch", "")) or (md.find(folder, url) if folder else None)
        if folder and w and (md.file_for(folder, w) or md.sheet_for(folder, w)):
            out.append(md.player(folder, w, "visuals", caption=f"{m.get('label') or f'Video {i}'}: {m.get('caption', '')}", link=url))
            continue
        if folder and url and not url.startswith(("http://", "https://")) and (Path(folder) / url).exists():
            out.append(md.cut_player(folder, Path(url), "visuals", caption=f"{m.get('label') or f'Video {i}'}: {m.get('caption', '')}"))
            continue
        if folder and url and not url.startswith(("http://", "https://")):
            continue  # a file in the run that doesn't exist (yet, or in this mode): no dead link
        safe = "#" if url.strip().lower().startswith(("javascript:", "data:", "vbscript:")) else url
        out.append(f"<a class='card lift' style='display:block;text-decoration:none' href='{_e(safe)}' target='_blank' rel='noopener'>"
                   f"<span class='label'>{_e(m.get('label') or f'Video {i}')}</span><p style='margin:4px 0 0'>{_e(m.get('caption'))}</p></a>")
    return "<div class='grid c3'>" + "".join(out) + "</div>"


def render(stage_id: str, data: dict, brand: str = "", progress: tuple = None, demo: bool = False, folder=None) -> str:
    stage = BY_ID[stage_id]
    kind = "Checkpoint" if stage.kind == "checkpoint" else "Stage"
    secs = []
    if data.get("flow"):
        secs.append("<section><div class='section-head'><h2>What happened</h2></div>" + _flow(data["flow"]) + "</section>")
    if data.get("stats"):
        secs.append("<section><div class='section-head'><h2>By the numbers</h2></div><div class='grid c4'>" + "".join(
            f"<div class='card stat'><b>{_e(s.get('value'))}</b><span>{_e(s.get('label'))}</span></div>" for s in data["stats"]) + "</div></section>")
    if data.get("chart"):
        secs.append("<section><div class='section-head'><h2>What stood out</h2></div>" + _chart(data["chart"]) + "</section>")
    if data.get("choices"):
        secs.append("<section><div class='section-head'><h2>Choices made, and why</h2></div>" + _choices(data["choices"]) + "</section>")
    if data.get("table"):
        secs.append("<section><div class='section-head'><h2>Detail</h2></div>" + _table(data["table"]) + "</section>")
    if data.get("media"):
        secs.append("<section><div class='section-head'><h2>Videos</h2></div>" + _media(data["media"], folder) + "</section>")
    nxt = data.get("next")
    dec = (f"<a class='btn' href='../reviews/{stage_id}.html'>The decision page</a>"
           if stage.kind == "checkpoint" and folder and (Path(folder) / "reviews" / f"{stage_id}.html").exists() else "")
    secs.append(f"<section><div class='card tint next-up'><div><span class='label'>Feeds into</span><p class='lead' style='margin:4px 0 0'>{_e(nxt or 'The next stage. The journey map shows it.')}</p></div>"
                f"<div class='btn-row'>{dec}<a class='btn' href='../journey.html'>Back to the journey</a></div></div></section>")
    body = f"""
<section class="hero"><div class="wrap">
  <div data-enter="1">{_phase_strip(stage)}</div>
  <div class="kicker" data-enter="1"><span class="pill">{kind}</span><span class="pill">{_e(stage.owner)}</span></div>
  <h1 data-enter="2">{_e(stage.name)}</h1>
  {f"<p class='lead' data-enter='3'>{_e(data['headline'])}</p>" if data.get('headline') else ''}
</div></section>
<div class="wrap">{''.join(secs)}</div>"""
    from . import media as md
    return theme.page(stage.name, body, brand=brand, crumb=f"{_e(stage.phase)} · {_e(stage.name)}", progress=progress, script=theme.BARS_SCRIPT, home="../journey.html", demo=demo, extra_css=md.CSS)


def checkpoint_data(folder: Path, cp: str) -> dict:
    """Build the visual for a checkpoint from its proposal and recorded decision."""
    state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    rec = state["stages"].get(cp, {})
    picks = rec.get("picks", [])
    proposal_file = folder / "proposals" / f"{cp}.json"
    proposal = json.loads(proposal_file.read_text(encoding="utf-8")) if proposal_file.exists() else {}
    options = proposal.get("options", [])
    by_id = {o.get("id"): o for o in options}
    recommended = [o.get("id") for o in options if o.get("recommended")]
    status = {APPROVED: "Approved", REJECTED: "Sent back"}.get(rec.get("status"), "Pending")
    data = {
        "headline": f"{status} by {rec.get('reviewer') or 'the reviewer'}: " + (", ".join(
            f"{p} ({by_id[p].get('title')})" if p in by_id else p for p in picks) or "no picks") + ".",
        "flow": [
            {"label": "Went in", "items": [f"{p.get('step')}: {p.get('detail')}" for p in proposal.get("path", [])] or ["Proposal"]},
            {"label": "Options on the table", "items": [f"{len(options)} options", f"Recommended: {', '.join(recommended) or 'none'}"]},
            {"label": "Decision", "items": [status, f"Picked: {', '.join(picks) or 'nothing'}"]},
        ],
        "stats": [{"label": "Options offered", "value": len(options)}, {"label": "Picked", "value": len(picks)},
                  {"label": "Matched the recommendation", "value": "Yes" if set(picks) == set(recommended) else "Partly" if set(picks) & set(recommended) else "No"}],
        "choices": [{"choice": f"{p}: {by_id.get(p, {}).get('title', '')}", "why": by_id.get(p, {}).get("why") or rec.get("notes", ""),
                     "by": rec.get("reviewer", "")} for p in picks],
    }
    scored = [o for o in options if o.get("score") not in (None, "", 0)]
    if scored:
        data["chart"] = {"title": "Option scores", "bars": [
            {"label": f"{o.get('id')} · {o.get('title')}", "value": o.get("score"), "highlight": o.get("id") in picks} for o in scored]}
    if rec.get("notes"):
        data["table"] = {"title": "Reviewer's reason", "columns": ["Reviewer", "Reason"], "rows": [[rec.get("reviewer", ""), rec["notes"]]]}
    media = [{"url": u, "label": f"{p} source {i}", "caption": by_id[p].get("title", "")}
             for p in picks if p in by_id for i, u in enumerate(by_id[p].get("sources", []), start=1)]
    if media:
        data["media"] = media
    return data


def build(run_folder, stage_id: str):
    """Write RUN/visuals/<stage>.html. Returns the path, or None if there's nothing to show yet."""
    folder = Path(run_folder)
    if stage_id not in BY_ID:
        raise ValueError(f"Unknown stage '{stage_id}'.")
    stage = BY_ID[stage_id]
    src = folder / "visuals" / f"{stage_id}.json"
    if src.exists():
        data = json.loads(src.read_text(encoding="utf-8"))
    elif stage.kind == "checkpoint":
        data = checkpoint_data(folder, stage_id)
    else:
        return None
    run = Run(folder)
    brand = run._load().get("brand", "")
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))
    (folder / "visuals").mkdir(exist_ok=True)
    out = folder / "visuals" / f"{stage_id}.html"
    out.write_text(render(stage_id, data, brand, progress, run.is_demo(), folder), encoding="utf-8")
    return out


def missing(run_folder) -> list:
    """Finished stages that still have no visual."""
    folder = Path(run_folder)
    statuses = dict((s.id, st) for s, st in Run(folder).status())
    return [s.id for s in STAGES if statuses[s.id] in (DONE, APPROVED) and not (folder / "visuals" / f"{s.id}.html").exists()]
