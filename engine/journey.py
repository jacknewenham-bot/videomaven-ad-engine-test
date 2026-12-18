"""The run's journey map: one page showing every stage, where you are, and where you come in.

Rebuilt after every init, done, decide, and reopen, at RUN/journey.html.
`next_card` gives the same "what's next" summary as text for the chat.
"""

import csv
import html
from pathlib import Path

from . import theme
from .run import APPROVED, DONE, REJECTED, SKIPPED, Run
from .stages import BY_ID as BY_ID_J, PHASES, STAGES


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def spend(folder: Path) -> float:
    path = Path(folder) / "costs.csv"
    if not path.exists():
        return 0.0
    with path.open(newline="", encoding="utf-8") as f:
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
                           f"Build the final plan: python -m engine export {run.folder}",
                           f"Then open {run.folder}/handoff.html for what to do next.", RULE])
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
    lines += ["", "In Claude Code, say \"next\" to continue, or say what to change.",
              f"See the run: python -m engine serve {run.folder}   (opens the map in your browser)", RULE]
    return "\n".join(lines)




def build(run_folder) -> Path:
    run = Run(run_folder)
    folder = Path(run_folder)
    state = run._load()
    statuses = dict((s.id, st) for s, st in run.status())
    nxt = run.next_stage()
    done = sum(1 for st in statuses.values() if st in (DONE, APPROVED))
    total = sum(1 for st in statuses.values() if st != SKIPPED) or 1
    maker = {"videoclaw": "VideoClaw makes the video", "film": "You film the video", "both": "VideoClaw and your own filming"}[run.mode()]
    brand = state["brand"]

    # Up next
    if nxt:
        you = (f"<p><span class='pill you'>You</span> {_e(nxt.you_do)}</p>" if nxt.you_do
               else "<p class='muted'>Nothing needed from you. Claude handles this one.</p>")
        action = ""
        if nxt.kind == "checkpoint" and (folder / "reviews" / f"{nxt.id}.html").exists():
            action = f"<a class='btn primary' href='reviews/{_e(nxt.id)}.html'>Open the decision page</a>"
        elif nxt.you_do:
            action = "<span class='pill teal'>Claude will ask you in the chat</span>"
        if (folder / "handoff.html").exists() and state["stages"].get("cp4", {}).get("status") == APPROVED:
            action += " <a class='btn' href='handoff.html'>What to do next</a>"
        next_html = (f"<div class='card tint next-up' data-enter='3'><div><span class='label'>Up next · {_e(nxt.phase)}</span>"
                     f"<h2 style='margin:4px 0 6px'>{_e(nxt.name)}</h2><p class='measure' style='margin:0 0 8px'>{_e(nxt.what)}</p>{you}</div>"
                     f"<div>{action}</div></div>")
    else:
        next_html = ("<div class='card inv next-up' data-enter='3'><div><span class='label'>Run complete</span><h2 style='margin:4px 0 6px'>Everything is approved</h2>"
                     "<p style='margin:0'>The plan, the scripts, and the VideoClaw brief are in this folder.</p></div><div><a class='btn' href='handoff.html'>What to do next</a></div></div>")

    done_ids = [s.id for s in STAGES if statuses[s.id] in (DONE, APPROVED) and (folder / "visuals" / f"{s.id}.html").exists()]
    last_html = ""
    if done_ids:
        last = BY_ID_J[done_ids[-1]]
        last_html = (f"<p class='muted' data-enter='4' style='margin-top:12px'>Just finished: <b>{_e(last.name)}</b>. "
                     f"<a href='visuals/{_e(last.id)}.html'>See what happened</a></p>")

    # Phase strip
    now_phase = nxt.phase if nxt else PHASES[-1]
    strip = []
    for ph in PHASES:
        ids = [s.id for s in STAGES if s.phase == ph and statuses[s.id] != SKIPPED]
        cls = "done" if ids and all(statuses[i] in (DONE, APPROVED) for i in ids) else ("now" if ph == now_phase else "")
        strip.append(f"<a class='{cls}' href='#{_e(ph.split('. ')[0])}'>{_e(ph)}</a>")

    # Columns
    cols = []
    for phase in PHASES:
        items = []
        for s in [x for x in STAGES if x.phase == phase]:
            st = statuses[s.id]
            if st == SKIPPED:
                items.append(f"<div class='st skip'><b>{_e(s.name)}</b><small>Not needed: {_e(maker)}</small></div>")
                continue
            cls = ["st"]
            if st in (DONE, APPROVED):
                cls.append("done")
            if nxt and s.id == nxt.id:
                cls.append("now")
            if s.kind == "checkpoint":
                cls.append("chk")
            if st == REJECTED:
                cls.append("rej")
            href = ""
            vis = folder / "visuals" / f"{s.id}.html"
            if vis.exists():
                href = f"visuals/{s.id}.html"
            elif s.kind == "checkpoint" and (folder / "reviews" / f"{s.id}.html").exists():
                href = f"reviews/{s.id}.html"
            elif s.output and st in (DONE, APPROVED) and (folder / s.output.split(" ")[0]).exists():
                href = s.output.split(" ")[0]
            tag = "<span class='pill you' style='float:right;margin-left:8px'>You</span>" if s.you_do else ""
            note = state["stages"].get(s.id, {}).get("notes", "")
            meta = _e(s.owner) + (f" · {_e(note)}" if note else "")
            inner = f"{tag}<b>{_e(s.name)}</b><small>{meta}</small>"
            items.append(f"<a class='{' '.join(cls)}' href='{_e(href)}'>{inner}</a>" if href else f"<div class='{' '.join(cls)}'>{inner}</div>")
        cols.append(f"<div class='ph' id='{_e(phase.split('. ')[0])}'><h3>{_e(phase)}</h3>{''.join(items)}</div>")

    cost = spend(folder)
    decisions = [(s, state["stages"][s.id]) for s in STAGES if s.kind == "checkpoint" and state["stages"].get(s.id, {}).get("status") in (APPROVED, REJECTED)]
    dec_html = ""
    if decisions:
        rows = "".join(f"<tr><td>{_e(s.name)}</td><td>{'Approved' if d['status'] == APPROVED else 'Sent back'}</td><td class='mono'>{_e(', '.join(d.get('picks', [])))}</td><td>{_e(d.get('reviewer', ''))}</td><td>{_e(d.get('notes', ''))}</td></tr>"
                       for s, d in decisions)
        dec_html = (f"<section><div class='wrap'><div class='section-head'><h2>Decisions so far</h2><span class='muted'>{len(decisions)} recorded</span></div>"
                    f"<div class='scroll'><table><thead><tr><th>Checkpoint</th><th>Decision</th><th>Picks</th><th>Who</th><th>Why</th></tr></thead><tbody>{rows}</tbody></table></div></div></section>")

    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Ad engine run</span><span class="pill">{_e(maker)}</span><span class="pill mono">${cost:.2f} data spend</span></div>
  <h1 data-enter="2">{_e(brand)}</h1>
  <div class="phases" data-enter="2">{''.join(strip)}</div>
  {next_html}{last_html}
</div></section>
<section><div class="wrap">
  <div class="section-head"><h2>The whole journey</h2><span class="muted"><span class="pill you">You</span> marks where you come in. Dashed cards are checkpoints. Click any card to see what happened.</span></div>
  <div class="cols">{''.join(cols)}</div>
</div></section>
{dec_html}"""
    out = folder / "journey.html"
    out.write_text(theme.page(f"{brand}: journey", body, brand=brand, crumb="Journey map", progress=(done, total), demo=run.is_demo()), encoding="utf-8")
    return out
