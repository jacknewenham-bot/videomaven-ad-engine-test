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

from .run import APPROVED, DONE, REJECTED, Run
from .stages import BY_ID, PHASES, STAGES

FLOW_LABELS = ("Went in", "What happened", "Came out")


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0d1416);--ink:light-dark(#14161a,#e8eef0);--mute:light-dark(#5b6168,#9aa6ab);--rule:light-dark(#d9dde0,#26343a);--teal:light-dark(#0b5d63,#5fb8bf);--tint:light-dark(#e6f1f1,#132a2d);--amber:light-dark(#8a5a00,#e0b25c)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px 64px}
h1{font:400 clamp(26px,4vw,40px)/1.1 Georgia,serif;margin:6px 0}
h2{font:600 13px/1.3 system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:var(--teal);margin:34px 0 12px}
.mute{color:var(--mute)}
.phases{display:flex;flex-wrap:wrap;gap:6px;font-size:12px}
.phases span{border:1px solid var(--rule);border-radius:999px;padding:3px 10px;color:var(--mute)}
.phases span.done{border-color:var(--teal);color:var(--teal)}
.phases span.now{background:var(--teal);border-color:var(--teal);color:var(--bg);font-weight:600}
.head{font-size:clamp(19px,2.4vw,24px);line-height:1.35;border-left:4px solid var(--teal);padding:4px 0 4px 14px;margin:18px 0 0}
.who{display:inline-block;font-size:12px;font-weight:600;padding:2px 9px;border-radius:999px;background:var(--ink);color:var(--bg)}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:0;align-items:stretch}
.box{border:1px solid var(--rule);border-radius:12px;padding:12px 14px;position:relative;margin:0 18px 14px 0}
.box b{display:block;font-size:13px;color:var(--teal);margin-bottom:6px}
.box ul{margin:0;padding-left:18px;font-size:15px}
.box:not(:last-child)::after{content:"\\2192";position:absolute;right:-17px;top:50%;transform:translateY(-50%);color:var(--teal);font-size:18px}
.box.out{border:2px solid var(--teal);background:var(--tint)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:12px}
.stat{border:1px solid var(--rule);border-radius:12px;padding:12px}
.stat b{display:block;font:400 30px/1.1 Georgia,serif}
.stat span{font-size:13px;color:var(--mute)}
.bars div{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr) 7.5em;gap:10px;align-items:center;font-size:14px;margin:7px 0}
.bars i{height:16px;background:var(--rule);border-radius:4px;display:block}
.bars i.h{background:var(--teal)}
.bars em{font-style:normal;color:var(--mute);text-align:right}
.ch{display:grid;gap:10px}
.c{border:1px solid var(--rule);border-radius:12px;padding:12px 14px;display:grid;grid-template-columns:auto 1fr;gap:4px 12px}
.c .ic{grid-row:span 3;width:28px;height:28px;border-radius:50%;background:var(--teal);color:var(--bg);display:grid;place-items:center;font-weight:700}
.c b{font-size:16px}
.c small{color:var(--mute)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:9px 8px;border-bottom:1px solid var(--rule)}
th{font-weight:600}
.media{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:10px}
.media a{display:block;border:1px solid var(--rule);border-radius:12px;padding:12px;text-decoration:none;color:var(--ink)}
.media a span{display:block;color:var(--teal);font-weight:600;margin-bottom:4px}
.next{border:2px solid var(--teal);border-radius:14px;padding:14px 16px;margin-top:34px;background:var(--tint)}
a{color:var(--teal)}
"""


def _phase_strip(stage) -> str:
    idx = PHASES.index(stage.phase)
    out = []
    for i, ph in enumerate(PHASES):
        cls = "now" if i == idx else ("done" if i < idx else "")
        out.append(f"<span class='{cls}'>{_e(ph)}</span>")
    return "<div class='phases'>" + "".join(out) + "</div>"


def _flow(flow) -> str:
    boxes = []
    for i, step in enumerate(flow):
        cls = "box out" if i == len(flow) - 1 else "box"
        items = "".join(f"<li>{_e(x)}</li>" for x in step.get("items", []))
        boxes.append(f"<div class='{cls}'><b>{_e(step.get('label', FLOW_LABELS[min(i, 2)]))}</b><ul>{items}</ul></div>")
    return "<div class='flow'>" + "".join(boxes) + "</div>"


def _chart(chart) -> str:
    bars = chart.get("bars", [])
    top = max([float(b.get("value") or 0) for b in bars] or [1]) or 1
    unit = chart.get("unit", "")
    rows = "".join(
        f"<div><span>{_e(b.get('label'))}</span>"
        f"<i class='{'h' if b.get('highlight') else ''}' style='width:{max(2, round(100 * float(b.get('value') or 0) / top))}%'></i>"
        f"<em>{_e(b.get('value'))}{(' ' + _e(unit)) if unit else ''}</em></div>"
        for b in bars
    )
    title = f"<p class='mute'>{_e(chart.get('title'))}. Highlighted: what we're taking forward.</p>" if chart.get("title") else ""
    return f"{title}<div class='bars' role='img' aria-label='{_e(chart.get('title', 'chart'))}'>{rows}</div>"


def _choices(choices) -> str:
    cards = []
    for i, c in enumerate(choices, start=1):
        alt = f"<small>Instead of: {_e(c.get('instead_of'))}</small>" if c.get("instead_of") else ""
        by = f" <small>· {_e(c.get('by'))}</small>" if c.get("by") else ""
        cards.append(f"<div class='c'><span class='ic'>{i}</span><b>{_e(c.get('choice'))}{by}</b>"
                     f"<span>{_e(c.get('why'))}</span>{alt}</div>")
    return "<div class='ch'>" + "".join(cards) + "</div>"


def _table(t) -> str:
    head = "".join(f"<th>{_e(c)}</th>" for c in t.get("columns", []))
    rows = "".join("<tr>" + "".join(f"<td>{_e(x)}</td>" for x in r) + "</tr>" for r in t.get("rows", []))
    title = f"<p class='mute'>{_e(t.get('title'))}</p>" if t.get("title") else ""
    return f"{title}<div class='scroll'><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>"


def _media(media) -> str:
    out = []
    for i, m in enumerate(media, start=1):
        url = str(m.get("url", ""))
        safe = "#" if url.strip().lower().startswith(("javascript:", "data:", "vbscript:")) else url
        out.append(f"<a href='{_e(safe)}' target='_blank' rel='noopener'><span>{_e(m.get('label') or f'Video {i}')}</span>{_e(m.get('caption'))}</a>")
    return "<div class='media'>" + "".join(out) + "</div>"


def render(stage_id: str, data: dict, brand: str = "") -> str:
    stage = BY_ID[stage_id]
    parts = [
        _phase_strip(stage),
        f"<p class='mute' style='margin-top:18px'>{_e(brand)} · {_e(stage.phase)} · "
        f"{'Checkpoint' if stage.kind == 'checkpoint' else 'Stage'} run by <span class='who'>{_e(stage.owner)}</span></p>",
        f"<h1>{_e(stage.name)}</h1>",
    ]
    if data.get("headline"):
        parts.append(f"<p class='head'>{_e(data['headline'])}</p>")
    if data.get("flow"):
        parts.append("<h2>What happened</h2>" + _flow(data["flow"]))
    if data.get("stats"):
        parts.append("<h2>By the numbers</h2><div class='stats'>" + "".join(
            f"<div class='stat'><b>{_e(s.get('value'))}</b><span>{_e(s.get('label'))}</span></div>" for s in data["stats"]) + "</div>")
    if data.get("chart"):
        parts.append("<h2>What stood out</h2>" + _chart(data["chart"]))
    if data.get("choices"):
        parts.append("<h2>Choices made, and why</h2>" + _choices(data["choices"]))
    if data.get("table"):
        parts.append("<h2>Detail</h2>" + _table(data["table"]))
    if data.get("media"):
        parts.append("<h2>Videos</h2>" + _media(data["media"]))
    nxt = data.get("next")
    parts.append(f"<div class='next'><b>Feeds into</b><p>{_e(nxt or 'The next stage. See the journey map.')}</p>"
                 f"<p><a href='../journey.html'>Back to the journey map</a></p></div>")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{_e(stage.name)}</title><style>{CSS}</style></head><body><main>{''.join(parts)}</main></body></html>")


def checkpoint_data(folder: Path, cp: str) -> dict:
    """Build the visual for a checkpoint from its proposal and recorded decision."""
    state = json.loads((folder / "state.json").read_text())
    rec = state["stages"].get(cp, {})
    picks = rec.get("picks", [])
    proposal_file = folder / "proposals" / f"{cp}.json"
    proposal = json.loads(proposal_file.read_text()) if proposal_file.exists() else {}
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
        data = json.loads(src.read_text())
    elif stage.kind == "checkpoint":
        data = checkpoint_data(folder, stage_id)
    else:
        return None
    brand = Run(folder)._load().get("brand", "")
    (folder / "visuals").mkdir(exist_ok=True)
    out = folder / "visuals" / f"{stage_id}.html"
    out.write_text(render(stage_id, data, brand))
    return out


def missing(run_folder) -> list:
    """Finished stages that still have no visual."""
    folder = Path(run_folder)
    statuses = dict((s.id, st) for s, st in Run(folder).status())
    return [s.id for s in STAGES if statuses[s.id] in (DONE, APPROVED) and not (folder / "visuals" / f"{s.id}.html").exists()]
