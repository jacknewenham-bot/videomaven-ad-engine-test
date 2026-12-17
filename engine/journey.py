"""The run's journey map: one page showing every stage, where you are, and where you come in.

Rebuilt after every init, done, decide, and reopen, at RUN/journey.html.
`next_card` gives the same "what's next" summary as text for the chat.
"""

import csv
import html
from pathlib import Path

from .run import APPROVED, DONE, REJECTED, SKIPPED, Run
from .stages import BY_ID as BY_ID_J, PHASES, STAGES


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def spend(folder: Path) -> float:
    path = Path(folder) / "costs.csv"
    if not path.exists():
        return 0.0
    with path.open(newline="") as f:
        return round(sum(float(r.get("usd") or 0) for r in csv.DictReader(f)), 2)


RULE = "-" * 48


def next_card(run: Run) -> str:
    """The next-step block. Always set apart from the stage's results by a divider."""
    stage = run.next_stage()
    statuses = dict((s.id, st) for s, st in run.status())
    done = sum(1 for st in statuses.values() if st in (DONE, APPROVED))
    total = sum(1 for st in statuses.values() if st != SKIPPED)
    if stage is None:
        return "\n".join([RULE, "NEXT STEP", "", f"All {total} stages done.",
                           f"Reply \"export\" to build the final plan: python -m engine export {run.folder}", RULE])
    rejected = statuses.get(stage.id) == REJECTED
    lines = [
        RULE,
        f"NEXT STEP  ·  {done} of {total} done  ·  {stage.phase}",
        "",
        f"{stage.name}" + ("  (sent back, redo it)" if rejected else ""),
        "",
        f"What happens: {stage.what}",
        f"What you do:  {stage.you_do}" if stage.you_do else "What you do:  nothing. Claude handles this one.",
    ]
    if stage.output:
        lines.append(f"You'll get:   {run.folder}/{stage.output}")
    lines += ["", "Reply \"next\" to continue, or tell me what to change.", f"Map: {run.folder}/journey.html", RULE]
    return "\n".join(lines)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0d1416);--ink:light-dark(#14161a,#e8eef0);--mute:light-dark(#5b6168,#9aa6ab);--rule:light-dark(#d9dde0,#26343a);--teal:light-dark(#0b5d63,#5fb8bf);--tint:light-dark(#e6f1f1,#132a2d)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 56px}
h1{font:400 clamp(26px,4vw,40px)/1.1 Georgia,serif;margin:0 0 6px}
.mute{color:var(--mute)}
.bar{height:10px;background:var(--rule);border-radius:6px;overflow:hidden;margin:14px 0 6px}
.bar i{display:block;height:100%;background:var(--teal)}
.last{border:1px solid var(--rule);border-radius:12px;padding:10px 14px;margin-top:18px}
.last b{margin-right:8px}
.next{border:2px solid var(--teal);border-radius:14px;padding:16px;margin:18px 0 26px;background:var(--tint)}
.next b{display:block;font-size:20px;margin:2px 0 8px}
.next p{margin:4px 0}
.you{display:inline-block;font-size:12px;font-weight:600;padding:2px 9px;border-radius:999px;background:var(--ink);color:var(--bg)}
.map{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:14px}
.ph h2{font:600 14px/1.3 system-ui,sans-serif;color:var(--teal);margin:0 0 8px}
.st{border:1px solid var(--rule);border-radius:10px;padding:8px 10px;margin-bottom:8px;font-size:14px}
.st.done{opacity:.6}.st.done b::before{content:"\\2713  ";color:var(--teal)}
.st.now{border:2px solid var(--teal);box-shadow:0 0 0 3px var(--tint)}
.st.chk{border-color:var(--ink);border-width:1.5px}
.st.rej{border-color:#b3261e}
.st.skip{border-style:dashed;opacity:.45}.st.skip b{text-decoration:line-through}
.st b{display:block;font-weight:600}
.st small{display:block;color:var(--mute);margin-top:2px}
.key{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 18px;font-size:13px;color:var(--mute)}
.key span{border:1px solid var(--rule);border-radius:999px;padding:2px 9px}
a{color:var(--teal)}
"""


def build(run_folder) -> Path:
    run = Run(run_folder)
    folder = Path(run_folder)
    state = run._load()
    statuses = dict((s.id, st) for s, st in run.status())
    nxt = run.next_stage()
    done = sum(1 for st in statuses.values() if st in (DONE, APPROVED))
    total = sum(1 for st in statuses.values() if st != SKIPPED) or 1
    pct = round(100 * done / total)
    maker = {"videoclaw": "VideoClaw makes the video", "film": "You film the video", "both": "VideoClaw and your own filming"}[run.mode()]

    if nxt:
        you = f"<p><span class='you'>You</span> {_e(nxt.you_do)}</p>" if nxt.you_do else "<p class='mute'>Nothing needed from you. Claude handles this one.</p>"
        review = ""
        if nxt.kind == "checkpoint" and (folder / "reviews" / f"{nxt.id}.html").exists():
            review = f"<p><a href='reviews/{_e(nxt.id)}.html'>Open the decision page</a></p>"
        next_html = f"<div class='next'><span class='mute'>Up next · {_e(nxt.phase)}</span><b>{_e(nxt.name)}</b><p>{_e(nxt.what)}</p>{you}{review}</div>"
    else:
        next_html = "<div class='next'><b>Run complete</b><p><a href='plan.md'>Open plan.md</a></p></div>"

    done_ids = [s.id for s in STAGES if statuses[s.id] in (DONE, APPROVED) and (folder / "visuals" / f"{s.id}.html").exists()]
    if done_ids:
        last = BY_ID_J[done_ids[-1]]
        next_html = (f"<div class='last'><span class='mute'>Just finished</span> <b>{_e(last.name)}</b> "
                     f"<a href='visuals/{_e(last.id)}.html'>See the visual summary</a></div>") + next_html

    cols = []
    for phase in PHASES:
        items = []
        for s in [x for x in STAGES if x.phase == phase]:
            st = statuses[s.id]
            cls = ["st"]
            if st in (DONE, APPROVED):
                cls.append("done")
            if nxt and s.id == nxt.id:
                cls.append("now")
            if s.kind == "checkpoint":
                cls.append("chk")
            if st == REJECTED:
                cls.append("rej")
            if st == SKIPPED:
                items.append(f"<div class='st skip'><b>{_e(s.name)}</b><small>Not needed: {_e(maker)}</small></div>")
                continue
            tag = "<span class='you'>You</span> " if s.you_do else ""
            out = ""
            if s.output and st in (DONE, APPROVED) and (folder / s.output.split(" ")[0]).exists():
                out = f"<small><a href='{_e(s.output.split(' ')[0])}'>{_e(s.output)}</a></small>"
            vis = folder / "visuals" / f"{s.id}.html"
            if vis.exists():
                out += f"<small><a href='visuals/{_e(s.id)}.html'>See what happened</a></small>"
            note = state["stages"].get(s.id, {}).get("notes", "")
            note_html = f"<small>Decision: {_e(note)}</small>" if note else ""
            items.append(f"<div class='{' '.join(cls)}'>{tag}<b>{_e(s.name)}</b><small>{_e(s.owner)}</small>{out}{note_html}</div>")
        cols.append(f"<div class='ph'><h2>{_e(phase)}</h2>{''.join(items)}</div>")

    cost = spend(folder)
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Journey: {_e(state['brand'])}</title><style>{CSS}</style></head><body><main>
<p class="mute">Ad engine run</p><h1>{_e(state['brand'])}</h1>
<div class="bar" role="img" aria-label="{pct}% complete"><i style="width:{pct}%"></i></div>
<p class="mute">{done} of {total} stages done · {_e(maker)} · {pct}% · data spend so far ${cost:.2f}</p>
{next_html}
<div class="key"><span><span class="you">You</span> needs you</span><span style="border-color:var(--ink)">Checkpoint: a person decides</span><span style="border:2px solid var(--teal)">Up next</span><span>&#10003; Done</span></div>
<div class="map">{''.join(cols)}</div>
</main></body></html>"""
    out = folder / "journey.html"
    out.write_text(page)
    return out
