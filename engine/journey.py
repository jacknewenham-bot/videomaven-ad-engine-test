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
        return "\n".join([RULE, "NEXT STEP", "", f"All {total} WMA stages done.",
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
    lines += ["", "In Claude Code, say \"next\" to continue your WMA run, or say what to change.",
              f"See your WMA run: python -m engine serve {run.folder}   (opens the map in your browser)", RULE]
    return "\n".join(lines)




PHASE_SHORT = {"1. Kickoff": "Kickoff", "2. Research": "Research", "3. Strategy": "Strategy", "4. Concepts": "Concepts",
               "5. Choose what to test": "Choose", "6. Scripts": "Scripts", "7. Video": "Video", "8. Launch": "Launch"}


def diagram(statuses: dict, nxt, folder: Path) -> str:
    """The process as one picture: eight phases on a track, each stage a dot beneath, checkpoints as diamonds.
    Done is filled, the current step pulses, not-needed is hollow and dashed. Every mark is a link."""
    W, H = 1200, 200
    n = len(PHASES)
    gap = W / n
    track_y = 70
    parts = [f"<svg class='map' viewBox='0 0 {W} {H}' role='img' aria-label='Where this run is, phase by phase'>"
             ]
    now_phase = nxt.phase if nxt else None
    # track segments
    last_done_x = None
    centers = [gap * i + gap / 2 for i in range(n)]
    parts.append(f"<path class='track' d='M{centers[0]:.0f} {track_y} H{centers[-1]:.0f}'/>")
    for i, ph in enumerate(PHASES):
        ids = [s.id for s in STAGES if s.phase == ph and statuses[s.id] != SKIPPED]
        done_all = bool(ids) and all(statuses[x] in (DONE, APPROVED) for x in ids)
        if done_all:
            last_done_x = centers[i]
    if last_done_x is not None:
        parts.append(f"<path class='track-done' d='M{centers[0]:.0f} {track_y} H{last_done_x:.0f}'/>")
    for i, ph in enumerate(PHASES):
        cx = centers[i]
        stages = [s for s in STAGES if s.phase == ph]
        ids = [s.id for s in stages if statuses[s.id] != SKIPPED]
        done_all = bool(ids) and all(statuses[x] in (DONE, APPROVED) for x in ids)
        any_done = any(statuses[x] in (DONE, APPROVED) for x in ids)
        cls = "done" if done_all else ("now" if ph == now_phase else ("part" if any_done else ""))
        anchor = ph.split(". ")[0]
        parts.append(f"<a href='#{anchor}'><circle class='n {cls}' cx='{cx:.0f}' cy='{track_y}' r='18'/>"
                     f"<text class='num' x='{cx:.0f}' y='{track_y}'>{i + 1}</text>"
                     f"<text class='ph{'' if cls else ' todo'}' x='{cx:.0f}' y='{track_y - 32}'>{_e(PHASE_SHORT.get(ph, ph))}</text></a>")
        # stage dots beneath, in a row (wrap to two rows if many)
        per_row = 4
        for j, st in enumerate(stages):
            row, col = divmod(j, per_row)
            k = min(len(stages), per_row)
            x = cx + (col - (k - 1) / 2) * 22
            y = track_y + 44 + row * 26
            stt = statuses[st.id]
            c = "done" if stt in (DONE, APPROVED) else ("now" if nxt and st.id == nxt.id else ("rej" if stt == REJECTED else ("skip" if stt == SKIPPED else "")))
            you = " you" if st.you_do and stt != SKIPPED else ""
            href = ""
            if (folder / "visuals" / f"{st.id}.html").exists():
                href = f"visuals/{st.id}.html"
            elif st.kind == "checkpoint" and (folder / "reviews" / f"{st.id}.html").exists():
                href = f"reviews/{st.id}.html"
            title = f"<title>{_e(st.name)}: {_e('not needed' if stt == SKIPPED else stt)}{' (you)' if you else ''}</title>"
            if st.kind == "checkpoint":
                shape = f"<rect class='st {c}{you}' x='{x - 7:.1f}' y='{y - 7:.1f}' width='14' height='14' transform='rotate(45 {x:.1f} {y:.1f})'>{title}</rect>"
            else:
                shape = f"<circle class='st {c}{you}' cx='{x:.1f}' cy='{y:.1f}' r='6.5'>{title}</circle>"
            if c == "now":
                shape += f"<circle class='pulse' cx='{x:.1f}' cy='{y:.1f}' r='9'/>"
            parts.append(f"<a href='{_e(href)}'>{shape}</a>" if href else shape)
        parts.append(f"<text class='lbl' x='{cx:.0f}' y='{H - 10}'>{sum(1 for x in ids if statuses[x] in (DONE, APPROVED))} of {len(ids)} done</text>")
    parts.append("</svg>")
    legend = ("<div class='legend'><span><i class='dot done'></i>done</span><span><i class='dot now'></i>now</span>"
              "<span><i class='dot'></i>to do</span><span><i class='dia'></i>checkpoint (you decide)</span>"
              "<span><i class='dot you'></i>thick ring: you come in</span><span><i class='dot skip'></i>not needed</span></div>")
    return "<div class='map-scroll'>" + "".join(parts) + "</div>" + legend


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

    findings_link = ""
    if (folder / "visuals" / "findings.html").exists():
        findings_link = "<p class='muted' data-enter='4' style='margin-top:12px'><a href='visuals/findings.html'>What the videos taught us</a>: hooks, beats, and what to copy, across every video watched. <a href='visuals/videos.html'>Watch them all</a>.</p>"
    done_ids = [s.id for s in STAGES if statuses[s.id] in (DONE, APPROVED) and (folder / "visuals" / f"{s.id}.html").exists()]
    last_html = ""
    if done_ids:
        last = BY_ID_J[done_ids[-1]]
        last_html = (f"<p class='muted' data-enter='4' style='margin-top:12px'>Just finished: <b>{_e(last.name)}</b>. "
                     f"<a href='visuals/{_e(last.id)}.html'>See what happened</a></p>")

    now_phase = nxt.phase if nxt else PHASES[-1]

    # Phase rows: closed by default, the current phase open
    rows = []
    for phase in PHASES:
        stages = [x for x in STAGES if x.phase == phase]
        ids = [x.id for x in stages if statuses[x.id] != SKIPPED]
        n_done = sum(1 for x in ids if statuses[x] in (DONE, APPROVED))
        is_now = phase == now_phase
        items = []
        for s in stages:
            st = statuses[s.id]
            if st == SKIPPED:
                items.append(f"<li class='skip'><span class='nm'>{_e(s.name)}</span><span class='who'>Not needed: {_e(maker)}</span></li>")
                continue
            href = ""
            if (folder / "visuals" / f"{s.id}.html").exists():
                href = f"visuals/{s.id}.html"
            elif s.kind == "checkpoint" and (folder / "reviews" / f"{s.id}.html").exists():
                href = f"reviews/{s.id}.html"
            mark = "done" if st in (DONE, APPROVED) else ("now" if nxt and s.id == nxt.id else ("rej" if st == REJECTED else ""))
            note = state["stages"].get(s.id, {}).get("notes", "")
            who = f"<span class='pill you'>You</span>" if s.you_do else f"<span class='who'>{_e(s.owner)}</span>"
            kind = "<span class='who'>checkpoint</span>" if s.kind == "checkpoint" else ""
            name = f"<a href='{_e(href)}'>{_e(s.name)}</a>" if href else _e(s.name)
            items.append(f"<li class='{mark}'><i></i><span class='nm'>{name}{(' <span class=who>· ' + _e(note) + '</span>') if note else ''}</span>{kind}{who}</li>")
        summary = ("Done" if n_done == len(ids) and ids else ("Now" if is_now else f"{n_done} of {len(ids)}"))
        rows.append(f"<details class='phase{' now' if is_now else ''}' id='{_e(phase.split('. ')[0])}'{' open' if is_now else ''}>"
                    f"<summary><span class='num'>{_e(phase.split('. ')[0])}</span><span class='ttl'>{_e(phase.split('. ', 1)[1])}</span>"
                    f"<span class='sum'>{_e(summary)}</span></summary><ul>{''.join(items)}</ul></details>")

    cost = spend(folder)
    decisions = [(s, state["stages"][s.id]) for s in STAGES if s.kind == "checkpoint" and state["stages"].get(s.id, {}).get("status") in (APPROVED, REJECTED)]
    dec_html = ""
    if decisions:
        drows = "".join(f"<tr><td>{_e(s.name)}</td><td>{'Approved' if d['status'] == APPROVED else 'Sent back'}</td><td class='mono'>{_e(', '.join(d.get('picks', [])))}</td><td>{_e(d.get('reviewer', ''))}</td><td>{_e(d.get('notes', ''))}</td></tr>"
                       for s, d in decisions)
        dec_html = (f"<section><div class='wrap'><div class='section-head'><h2>Decisions so far</h2><span class='muted'>{len(decisions)} recorded</span></div>"
                    f"<div class='scroll'><table><thead><tr><th>Checkpoint</th><th>Decision</th><th>Picks</th><th>Who</th><th>Why</th></tr></thead><tbody>{drows}</tbody></table></div></div></section>")

    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">WMA run</span><span class="pill">{_e(maker)}</span><span class="pill mono">${cost:.2f} data spend</span></div>
  <h1 data-enter="2">{_e(brand)}</h1>
  {next_html}{last_html}{findings_link}
</div></section>
<section><div class="wrap">
  <div class="section-head"><h2>The process</h2><span class="muted">Eight phases, 28 steps, six places you decide. Click any mark to see what happened.</span></div>
  {diagram(statuses, nxt, folder)}
</div></section>
<section><div class="wrap">
  <div class="section-head"><h2>Step by step</h2><span class="muted">The current phase is open. Open any other to see its steps.</span></div>
  <div class="phases-list">{''.join(rows)}</div>
</div></section>
{dec_html}"""
    out = folder / "journey.html"
    out.write_text(theme.page(f"{brand}: journey", body, brand=brand, crumb="Journey map", progress=(done, total), demo=run.is_demo()), encoding="utf-8")
    return out
