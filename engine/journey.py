"""The run's journey map: one phase at a time, the person always knows where they are.

Rebuilt after every init, done, decide, and reopen, at RUN/journey.html.
Design: a 300px ink sidebar lists the eight phases; the paper panel shows one
phase with its steps (left) and its checkpoints as cards (right). Markup, CSS,
and script come from the design hand-off in engine/assets/journey.{css,js}.
`next_card` gives the same "what's next" summary as text for the chat.
"""

import base64
import csv
import html
import re
from pathlib import Path

from . import theme
from .run import APPROVED, DONE, REJECTED, SKIPPED, Run
from .stages import BY_ID as BY_ID_J, PHASES, STAGES

ASSETS = Path(__file__).resolve().parent / "assets"


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def spend(folder: Path) -> float:
    path = Path(folder) / "costs.csv"
    if not path.exists():
        return 0.0
    with path.open(newline="", encoding="utf-8") as f:
        return round(sum(float(r.get("usd") or 0) for r in csv.DictReader(f)), 2)


RULE = "-" * 48


def next_card(run: Run, url: str = None) -> str:
    """The next-step block. Always set apart from the stage's results by a divider."""
    stage = run.next_stage()
    statuses = dict((s.id, st) for s, st in run.status())
    done = sum(1 for st in statuses.values() if st in (DONE, APPROVED))
    total = sum(1 for st in statuses.values() if st != SKIPPED)
    if stage is None:
        page = f"Your WMA page: {url}" if url else f"Open your WMA page: ./wma open {run.folder}"
        from .export import is_current
        if (run.folder / "plan.md").exists() and not is_current(run.folder):
            return "\n".join([RULE, "NEXT STEP", "", f"All {total} WMA stages done, but something changed since plan.md was exported.",
                               f"Export again so the plan matches: ./wma export {run.folder}", page, RULE])
        if (run.folder / "plan.md").exists():
            return "\n".join([RULE, "YOUR WMA RUN IS COMPLETE", "", f"All {total} WMA stages are done and the plan is exported.",
                               f"The plan: {run.folder}/plan.md", f"What to do next: {run.folder}/handoff.html",
                               "Nothing else to run. To test another angle, say \"tweak the plan\" in Claude Code, or start a new run.", page, RULE])
        return "\n".join([RULE, "NEXT STEP", "", f"All {total} WMA stages done. One step left.",
                           f"Build the final plan: ./wma export {run.folder}",
                           f"Then open {run.folder}/handoff.html for what to do next.", page, RULE])
    rejected = statuses.get(stage.id) == REJECTED
    stale = (run._load()["stages"].get(stage.id) or {}).get("stale", "")
    lines = [
        RULE,
        f"NEXT STEP  ·  {done} of {total} done  ·  {stage.phase}",
        "",
        f"{stage.name}" + ("  (sent back, decide again)" if rejected else f"  (redo it: {stale})" if stale else ""),
        "",
        f"What happens: {stage.what}",
        f"What you do:  {stage.you_do}" if stage.you_do else "What you do:  Nothing. Claude handles this one.",
    ]
    if stage.output:
        lines.append(f"You'll get:   {run.folder}/{stage.output}")
    st_all = run._load()["stages"]
    if (st_all.get("cp4") or {}).get("status") == APPROVED:
        from .export import is_current
        if not (run.folder / "plan.md").exists():
            lines += ["", f"Your plan is approved. Export it any time: ./wma export {run.folder}"]
        elif not is_current(run.folder):
            lines += ["", f"plan.md is out of date: something changed since it was exported. Export again: ./wma export {run.folder}"]
    if run._load().get("delegate"):
        lines += ["", "Claude decides: Claude takes its recommendation at each checkpoint, recorded as Claude (delegated).",
                  "It still stops for you before any paid call over budget, before launch, and before anything is published."]
    tm = run.test_mode()
    if tm:
        lines += ["", "Test mode: dummy data. Claude fills in every answer, makes no paid calls, and doesn't ask you questions.",
                  "Checkpoints: " + ("Claude takes its own recommendation and records it as Claude (test mode). Say stop to decide one yourself."
                                     if tm.get("decide") == "claude" else "you decide each one, on the page or in the chat.")]
    lines += ["", "In Claude Code, say \"next\" to continue your WMA run, or say what to change.",
              (f"Your WMA page: {url}" if url else f"Open your WMA page: ./wma open {run.folder}"), RULE]
    from .production import name_tool, tool_of
    return name_tool("\n".join(lines), tool_of(run.folder))






# ---------- run data -> the page's data shape (see the hand-off's data contract) ----------

def phase_id(phase: str) -> str:
    """'5. Choose what to test' -> 'choose-what-to-test' (used in the page address)."""
    name = phase.split(". ", 1)[-1]
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def phase_name(phase: str) -> str:
    return phase.split(". ", 1)[-1]


def _who(stage) -> str:
    o = (stage.owner or "").lower()
    if stage.kind == "checkpoint" or "you" in o or "founder" in o or "reviewer" in o:
        return "You"
    if "videoclaw" in o:
        return "VideoClaw"
    return "Claude"


SPECIAL_PAGES = {"rank": "visuals/matrix.html", "shortlist": "visuals/scorecard.html"}


def _href(folder: Path, stage, status: str):
    """The page for a stage, or None until it exists."""
    special = SPECIAL_PAGES.get(stage.id)
    if special and (folder / special).exists():
        return special
    if stage.kind == "checkpoint":
        review = folder / "reviews" / f"{stage.id}.html"
        visual = folder / "visuals" / f"{stage.id}.html"
        if status in (APPROVED,) and visual.exists():
            return f"visuals/{stage.id}.html"
        if review.exists():
            return f"reviews/{stage.id}.html"
        return f"visuals/{stage.id}.html" if visual.exists() else None
    visual = folder / "visuals" / f"{stage.id}.html"
    return f"visuals/{stage.id}.html" if visual.exists() else None


SUBTITLE = {"listening": ("Open social listening", "No buyer profile assumed"), "brand-assets": ("Share brand assets", "For VideoClaw")}


def _split(stage):
    """A step's name and its short subtitle: 'Own ads audit: your campaigns' -> ('Own ads audit', 'Your campaigns')."""
    if stage.id in SUBTITLE:
        return SUBTITLE[stage.id]
    if ": " in stage.name:
        t, sub = stage.name.split(": ", 1)
        return t, sub[:1].upper() + sub[1:]
    return stage.name, ""


def _cp_id(stage_id: str) -> str:
    return stage_id[2:] if stage_id.startswith("cp") else stage_id


def _cp_title(stage) -> str:
    return stage.name.split(": ", 1)[-1] if ": " in stage.name else stage.name


def _cp_title_case(t: str) -> str:
    return t[0].upper() + t[1:] if t else t


def run_data(run: Run) -> dict:
    folder = Path(run.folder)
    state = run._load()
    statuses = dict((s.id, st) for s, st in run.status())
    nxt = run.next_stage()
    maker = run.mode()
    skip_reason = {"videoclaw": "VideoClaw makes the video", "film": "you film the video", "both": "VideoClaw and your filming cover it"}[maker]

    def st_state(stage):
        st = statuses[stage.id]
        if st == SKIPPED:
            return "skipped"
        if st in (DONE, APPROVED):
            return "done"
        if st == REJECTED or (nxt and stage.id == nxt.id):
            return "now"
        return "todo"

    phases = []
    for ph in PHASES:
        stages = [s for s in STAGES if s.phase == ph]
        steps, gates = [], []
        for s in stages:
            state_ = st_state(s)
            d = state["stages"].get(s.id, {})
            if s.kind == "checkpoint":
                g = {"id": _cp_id(s.id), "title": _cp_title_case(_cp_title(s)), "state": state_, "href": _href(folder, s, statuses[s.id]),
                     "sent_back": statuses[s.id] == REJECTED}
                if state_ == "done":
                    g.update({"picks": list(d.get("picks") or []), "why": d.get("notes", ""), "who": d.get("reviewer", "")})
                gates.append(g)
            else:
                title, sub = _split(s)
                step = {"title": title, "who": _who(s), "state": state_, "href": _href(folder, s, statuses[s.id])}
                if sub:
                    step["detail"] = sub
                if state_ == "skipped":
                    step = {"title": s.name, "state": "skipped"}
                elif s.you_do and state_ == "now":
                    step["detail"] = s.you_do
                steps.append(step)
        p = {"id": phase_id(ph), "name": phase_name(ph), "steps": steps, "checkpoints": gates}
        if any(x["state"] == "skipped" for x in steps):
            p["skip_reason"] = skip_reason
        phases.append(p)

    # status line and the one main action
    handoff = (folder / "handoff.html").exists() and state["stages"].get("cp4", {}).get("status") == APPROVED
    if nxt is None:
        status, action = "Everything is approved.", {"label": "What to do next", "href": "handoff.html" if handoff else ("plan.md" if (folder / "plan.md").exists() else "journey.html")}
    elif nxt.kind == "checkpoint":
        n = _cp_id(nxt.id)
        status = f"Checkpoint {n} was sent back. Decide again." if statuses[nxt.id] == REJECTED else f"Checkpoint {n} is waiting for you."
        href = _href(folder, nxt, statuses[nxt.id])
        action = {"label": f"Open checkpoint {n}", "href": href} if href else {"label": "Claude will ask you in the chat", "href": None}
    elif nxt.you_do:
        status = f"Next: {nxt.name}. Claude will ask you in the chat."
        action = {"label": "What to do next", "href": "handoff.html"} if handoff else {"label": "", "href": None}
    else:
        status = f"Next: {nxt.name}." + (f" Being redone because {(state['stages'].get(nxt.id) or {}).get('stale')}." if (state['stages'].get(nxt.id) or {}).get('stale') else "")
        action = {"label": "What to do next", "href": "handoff.html"} if handoff else {"label": "", "href": None}

    _attach_videos(folder, phases, statuses)
    try:
        from . import activity
        found = activity.summary(folder)
        n_search = len(activity.entries(folder))
    except Exception:
        found, n_search = [], 0
    try:
        from . import matrix as _mx
        mini = _mx.mini_html(folder)
    except Exception:
        mini = ""
    if mini:
        for p in phases:
            if p["id"] == "strategy":
                p["matrix"] = mini
    if found:
        for p in phases:
            if p["id"] == "research":
                p["searched"] = {"items": found, "searches": n_search}
    data = {"name": state.get("brand", ""), "status": status, "action": action, "phases": phases}
    pages = {"research": [("visuals/research.html", "What Claude searched"), ("visuals/videos.html", "Every video"), ("visuals/report.html", "Research report")],
             "strategy": [("visuals/matrix.html", "Opportunity matrix"), ("visuals/scoring.html", "How angles were ranked")],
             "concepts": [("visuals/scorecard.html", "Concept scorecard")],
             "choose-what-to-test": [("visuals/matrix.html", "Opportunity matrix"), ("visuals/scorecard.html", "Concept scorecard")]}
    for p in phases:
        p["pages"] = [(h, t) for h, t in pages.get(p["id"], []) if (folder / h).exists()]
    if (folder / "visuals" / "findings.html").exists():
        data["findings_href"] = "visuals/findings.html"
    if (folder / "visuals" / "videos.html").exists():
        data["videos_href"] = "visuals/videos.html"
    for key, page in (("matrix_href", "visuals/matrix.html"), ("research_href", "visuals/research.html"), ("report_href", "visuals/report.html"), ("scoring_href", "visuals/scoring.html"), ("scorecard_href", "visuals/scorecard.html")):
        if (folder / page).exists():
            data[key] = page
    from . import comments as cm
    data["open_comments"] = len(cm.open_comments(folder))
    if run.test_mode():
        data["note"] = "Test run with dummy data. Nothing here is real."
    if run.is_demo():
        data["note"] = "A made-up coffee brand, every answer filled in."
        data["run_hint"] = "To do yours, open the folder in Claude Code and say"
    return data


# ---------- videos on the map ----------

# Where each kind of video belongs on the map (its findings.json "kind").
KIND_PHASE = [("own", "research", "Your ads"), ("competitor", "research", "Competitor ads"), ("outlier", "strategy", "Organic outliers"),
              ("organic", "strategy", "Organic posts"), ("reference", "choose-what-to-test", "References")]


def _attach_videos(folder: Path, phases: list, statuses: dict) -> None:
    """Give each phase the videos it found or made, so the map shows them in place."""
    from . import findings as fnd, media
    import json as _json
    by_id = {p["id"]: p for p in phases}
    items = fnd.load(folder)
    style = {}
    if (folder / "style.json").exists():
        try:
            style = _json.loads((folder / "style.json").read_text(encoding="utf-8"))
        except ValueError:
            style = {}
    chosen = {media.find(folder, s) for s in (style.get("primary") or {}).get("sources", [])} - {None}
    for i in items:
        f = i["findings"]
        kind = str(f.get("kind", "")).lower()
        target, label = "strategy", "Watched"
        for key, ph, lab in KIND_PHASE:
            if key in kind:
                target, label = ph, lab
                break
        cap = f.get("video") or i["id"]
        v = {"id": i["id"], "label": label, "caption": cap, "source": f.get("source", ""), "chosen": i["id"] in chosen,
             "hook": f.get("hook_type", ""), "html": media.player(folder, i["id"], "", caption=cap, link=f.get("source", ""))}
        if v["html"]:
            by_id.get(target, by_id["strategy"]).setdefault("videos", []).append(v)
            if v["chosen"] and target != "choose-what-to-test":
                by_id["choose-what-to-test"].setdefault("videos", []).insert(0, dict(v, label="The one we copy"))
    # the whole reference board, from checkpoint 3b's proposal
    board = folder / "proposals" / "cp3b.json"
    if board.exists():
        try:
            prop = _json.loads(board.read_text(encoding="utf-8"))
        except ValueError:
            prop = {}
        shown = {v["id"] for v in by_id["choose-what-to-test"].get("videos", [])}
        picks = set((_json.loads((folder / "state.json").read_text(encoding="utf-8"))["stages"].get("cp3b", {}) or {}).get("picks", []))
        for o in prop.get("options", []):
            if o.get("group") != "primary":
                continue
            w = str(o.get("watch", "")) or media.find(folder, (o.get("sources") or [""])[0])
            if not w or w in shown:
                continue
            html_ = media.player(folder, w, "", caption=f"{o.get('id')}: {o.get('title', '')}", link=next((s for s in o.get("sources", []) if str(s).startswith("http")), ""))
            if html_:
                shown.add(w)
                by_id["choose-what-to-test"].setdefault("videos", []).append(
                    {"id": w, "label": "On the reference board", "caption": o.get("title", ""), "chosen": o.get("id") in picks, "hook": "", "html": html_})
    for rel, label in media.cuts(folder):
        by_id["video"].setdefault("videos", []).append({"id": rel.stem, "label": "Our cut", "caption": label, "chosen": False, "hook": "",
                                                       "html": media.cut_player(folder, rel, "", caption=f"Our cut: {label}")})
    total = sum(len(p.get("videos", [])) for p in phases)
    for p in phases:
        p["videos_total"] = total


def _mini_css() -> str:
    from .matrix import MINI_CSS
    return MINI_CSS


def pages_html(p) -> str:
    if not p.get("pages"):
        return ""
    return '<p class="pages">' + "".join(f'<a href="{_e(h)}">{_e(t)}</a>' for h, t in p["pages"]) + "</p>"


def searched_html(p) -> str:
    s = p.get("searched")
    if not s:
        return ""
    tiles = "".join(f'<li data-comment="source:{_e(k)}" data-comment-label="{_e(t)}"><a href="visuals/research.html#{_e(k)}"><b>{c:,}</b><span>{_e(u)}</span><em>{_e(t)}</em></a></li>' for t, c, u, k in s["items"])
    return (f'<div class="searched"><h2>What Claude searched and scraped <span>{s["searches"]} search{"es" if s["searches"] != 1 else ""} logged</span></h2>'
            f'<ul>{tiles}</ul><p class="vall"><a href="visuals/research.html">Every source, query, and result, with links</a></p></div>')


def videos_html(p) -> str:
    vids = p.get("videos") or []
    if not vids:
        return ""
    groups = {}
    for v in vids:
        groups.setdefault(v["label"], []).append(v)
    blocks = []
    for label, vs in groups.items():
        cards = "".join(
            f'<div class="vcard{" is-chosen" if v.get("chosen") or label == "The one we copy" else ""}">{v["html"]}'
            + (f'<p class="vmeta">Hook: {_e(v["hook"])}</p>' if v.get("hook") else "") + "</div>" for v in vs)
        blocks.append(f'<div class="vgroup"><h2>{_e(label)} <span>{len(vs)}</span></h2><div class="vrow">{cards}</div></div>')
    return (f'<div class="videos">{"".join(blocks)}'
            f'<p class="vall"><a href="visuals/videos.html">All {p.get("videos_total", len(vids))} videos</a> · <a href="visuals/findings.html">What they taught us</a></p></div>')


VIDEO_CSS = """
.phase, .panel { min-width: 0; }
.videos, .vgroup, .vrow { min-width: 0; max-width: 100%; }
.videos { margin-top: 0; border-top: 1px solid var(--line); padding-top: 24px; display: grid; gap: 28px; }
.vgroup h2 { font-family: var(--body); font-size: 15px; font-weight: 600; margin: 0 0 12px; letter-spacing: 0; text-transform: none; }
.vgroup h2 span { color: var(--muted); font-weight: 400; margin-left: 4px; }
.vrow { display: flex; gap: 16px; overflow-x: auto; padding-bottom: 8px; scroll-snap-type: x mandatory; }
.vcard { flex: 0 0 180px; scroll-snap-align: start; }
.vcard.is-chosen .player { outline: 3px solid var(--green, #347a50); outline-offset: 2px; }
.vcard .player { margin: 0; border: 1px solid var(--line); border-radius: 14px; overflow: hidden; background: #000; }
.vcard video { display: block; width: 100%; aspect-ratio: 9/16; object-fit: cover; background: #000; }
.vcard img { display: block; width: 100%; background: #fff; }
.vcard figcaption { padding: 8px 10px; font-size: 14px; line-height: 1.35; color: var(--muted); background: var(--paper, #f1ede1); }
.vcard figcaption a { color: inherit; }
.vmeta { margin: 6px 2px 0; font-size: 14px; color: var(--muted); }
.vall { margin: 0; font-size: 15px; }
.searched { margin-top: 0; border-top: 1px solid var(--line); padding-top: 24px; }
.searched h2 { font-family: var(--body); font-size: 15px; font-weight: 600; margin: 0 0 12px; letter-spacing: 0; text-transform: none; }
.searched h2 span { color: var(--muted); font-weight: 400; margin-left: 6px; }
.searched ul { list-style: none; margin: 0 0 12px; padding: 0; display: grid; column-gap: 32px; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); }
.searched li { position: relative; border-top: 1px solid var(--line); }
.searched li a { display: grid; grid-template-columns: 4.6em 1fr; column-gap: 12px; align-items: baseline; padding: 10px 0; color: inherit; text-decoration: none; font-size: 15px; }
.searched li b { grid-row: span 2; font-size: 21px; font-weight: 600; font-variant-numeric: tabular-nums; }
.searched li em { font-style: normal; font-weight: 600; }
.searched li span { grid-column: 2; color: var(--muted); }
.searched li a:hover em { text-decoration: underline; }
.cm-open { margin-left: 4px; color: var(--muted); }
.pages { margin: 0; display: flex; flex-wrap: wrap; gap: 8px 24px; font-size: 16px; }
.pages a { color: var(--ink); text-decoration-color: var(--green-2, #538d63); text-underline-offset: 4px; font-weight: 500; }
.vall a { color: var(--ink, #14151a); }
@media (max-width: 720px) { .vcard { flex-basis: 150px; } }
"""


# ---------- rendering (from the hand-off's render.py) ----------

ICONS = {
    "done": '<path d="M3 8.5l3.2 3.2L13 5"/>',
    "todo": '<circle cx="8" cy="8" r="6" stroke-width="1.5" stroke-dasharray="2 2"/>',
    "now": '<circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="2" fill="currentColor" stroke="none"/>',
    "arrow": '<path d="M3 8h10M9 4l4 4-4 4"/>',
}
STATE_TEXT = {"done": "Done", "now": "Now", "todo": "To do"}


def icon(name):
    return f'<svg class="ico" viewBox="0 0 16 16" aria-hidden="true">{ICONS[name]}</svg>'


def link(href, cls, inner):
    if href:
        return f'<a class="{cls}" href="{_e(href)}">{inner}</a>'
    return f'<div class="{cls}">{inner}</div>'


def phase_state(phase):
    states = [x["state"] for x in phase["steps"] + phase["checkpoints"] if x["state"] != "skipped"]
    if not states or all(s == "done" for s in states):
        return "done"
    return "todo" if all(s == "todo" for s in states) else "now"


def step_html(s, mixed):
    mark = icon(s["state"]) + f'<span class="vh">{STATE_TEXT[s["state"]]}: </span>' if mixed else ""
    sub = f'<span class="sub">{_e(s["detail"])}</span>' if s.get("detail") else ""
    body = f'{mark}<span class="main"><span class="t">{_e(s["title"])}</span>{sub}</span><span class="who">{_e(s["who"])}</span>'
    return f'<li>{link(s.get("href"), "step is-" + s["state"], body)}</li>'


def gate_html(g):
    who = str(g.get("who") or "").lower()
    by_claude = "claude" in who
    label = {"done": (("Claude approved, test mode" if "test" in who else "Claude approved for you") if by_claude else "You approved") + icon("done"),
             "now": "Sent back, decide again" if g.get("sent_back") else "Waiting for you", "todo": "You decide"}[g["state"]]
    out = f'<span class="top"><span>Checkpoint {_e(g["id"])}</span><span class="state">{label}</span></span><span class="t">{_e(g["title"])}</span>'
    if g["state"] == "done":
        if g.get("why"):
            why = str(g["why"]).rstrip(".")
            out += f'<span>{_e(why)}.</span>'
        if g.get("picks"):
            out += f'<span class="picks">Picked {_e(", ".join(g["picks"]))}</span>'
    elif g["state"] == "now":
        out += f'<span class="go">Open checkpoint {_e(g["id"])}</span>' if g.get("href") else '<span class="picks">Claude will ask you in the chat.</span>'
    return link(g.get("href"), "gate is-" + g["state"], out)


def phase_html(p):
    live = [s for s in p["steps"] if s["state"] != "skipped"]
    skipped = [s["title"] for s in p["steps"] if s["state"] == "skipped"]
    mixed = phase_state(p) != "done"
    steps = "".join(step_html(s, mixed) for s in live)
    skip = ""
    if skipped:
        names = ", ".join(t[0].lower() + t[1:] for t in skipped)
        skip = f'<p class="skipped">Not needed, because {_e(p["skip_reason"])}: {_e(names)}.</p>'
    gates = f'<div class="gates">{"".join(map(gate_html, p["checkpoints"]))}</div>' if p["checkpoints"] else ""
    return (f'<section class="phase" id="{_e(p["id"])}" aria-labelledby="{_e(p["id"])}-h">'
            f'<h1 id="{_e(p["id"])}-h" tabindex="-1">{_e(p["name"])}</h1>'
            f'<div class="cols"><div><ul class="steps">{steps}</ul>{skip}</div>{gates}</div>{pages_html(p)}{p.get("matrix", "")}{searched_html(p)}{videos_html(p)}</section>')


def nav_html(p):
    st = phase_state(p)
    items = [x for x in p["steps"] + p["checkpoints"] if x["state"] != "skipped"]
    done = sum(x["state"] == "done" for x in items)
    end = f'<span class="count">{done} of {len(items)}</span>' if st == "now" else icon(st) + f'<span class="vh">, {STATE_TEXT[st].lower()}</span>'
    return f'<a class="is-{st}" href="#{_e(p["id"])}"><span>{_e(p["name"])}</span>{end}</a>'


def render(run_data_: dict) -> str:
    run = run_data_
    phases = run["phases"]
    start = next((i for i, p in enumerate(phases) if phase_state(p) != "done"), len(phases) - 1)
    css = (ASSETS / "journey.css").read_text(encoding="utf-8")
    js = (ASSETS / "journey.js").read_text(encoding="utf-8")
    figtree = '@font-face{font-family:"Bruno Ace";src:url(data:font/woff2;base64,' + theme.BRUNO_B64 + ') format("woff2");font-weight:400;font-display:swap}' + \
        '@font-face{font-family:"Figtree";src:url(data:font/woff2;base64,' + theme.FIGTREE_B64 + ') format("woff2");font-weight:300 900;font-display:swap}'
    links = []
    if run.get("findings_href"):
        links.append(f'<a href="{_e(run["findings_href"])}">What the videos taught us</a>')
    extra = (" " + " · ".join(links)) if links else ""
    if run.get("open_comments"):
        n = run["open_comments"]
        extra += f' <span class="cm-open">{n} open comment{"s" if n != 1 else ""}. Claude reads them before the next step.</span>'
    note = f'<span>{_e(run["note"])} </span>' if run.get("note") else ""
    cta = f'<span>{_e(run["run_hint"])} <strong>run this</strong></span>' if run.get("run_hint") else ""
    act = run.get("action") or {}
    action = (f'<a class="btn btn-main" href="{_e(act["href"])}">{_e(act["label"])}{icon("arrow")}</a>' if act.get("href") and act.get("label")
              else (f'<span class="btn btn-main" aria-disabled="true">{_e(act["label"])}</span>' if act.get("label") else '<span class="btn-main" hidden></span>'))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(run["name"])}: WMA journey</title>
<style>
{figtree}
{css}{VIDEO_CSS}{_mini_css()}</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<div class="app">
<aside class="side"><div class="side-in">
<a class="brand" href="journey.html"><span class="brand-mark"><img src="data:image/png;base64,{theme.BIRD_B64}" alt=""></span>VIDEOMAVEN</a>
<nav class="phases" aria-label="Phases">
{chr(10).join(map(nav_html, phases))}
</nav></div>
<p class="note"><b>{_e(run["name"])}</b>{note}{cta}</p>
</aside>
<main class="panel" id="main" data-start="{start}">
<div class="status"><p><strong>{_e(run["status"])}</strong>{extra}</p>{action}</div>
{chr(10).join(map(phase_html, phases))}
<div class="pager"><p id="where" aria-live="polite"></p><div><button class="btn" id="back" type="button">Previous phase</button><button class="btn" id="next" type="button">Next phase</button></div></div>
</main>
</div>
<script>
{js}</script>
</body>
</html>
"""


NAV_JS = """(function(){var D=%s;
var nav=document.currentScript&&document.currentScript.previousElementSibling;if(!nav||!nav.classList.contains('wnav'))nav=document.querySelector('.wnav');if(!nav)return;
var P=nav.getAttribute('data-prefix')||'',H=nav.getAttribute('data-here')||'';
nav.innerHTML=D.phases.map(function(p){var h=p.html.replace('href="#','href="'+P+'journey.html#');if(p.id===H)h=h.replace('<a ','<a aria-current="page" ');return h;}).join('');
function prog(){var pr=document.querySelector('.wstatus .progress');if(pr&&D.total){pr.querySelector('span').textContent=D.done+' of '+D.total+' done';var b=pr.querySelector('b');if(b)b.style.width=Math.round(100*D.done/D.total)+'%%';}}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',prog);else prog();
})();"""


def build(run_folder) -> Path:
    import json as _json
    run = Run(run_folder)
    folder = Path(run_folder)
    data = run_data(run)
    out = folder / "journey.html"
    from .production import name_tool, tool_of
    theme.write(out, name_tool(render(data), tool_of(folder)), encoding="utf-8")
    # every other page loads this, so its sidebar and progress always match the journey
    statuses = [st for _, st in run.status()]
    nav = {"phases": [{"id": p["id"], "html": nav_html(p)} for p in data["phases"]],
           "done": sum(1 for st in statuses if st in (DONE, APPROVED)), "total": sum(1 for st in statuses if st != SKIPPED)}
    theme.write(folder / "wma-nav.js", NAV_JS % _json.dumps(nav), encoding="utf-8")
    return out
