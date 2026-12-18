"""The reference board and the style pick at checkpoint 3b.

The board (RUN/proposals/cp3b.json) has two kinds of option:
- Primary styles (group "primary"): eight to 12 options. Each is ONE real video
  from the research that Claude has watched, with its shots measured
  ("shots", from `engine watch`). VideoClaw remakes the picked one shot for
  shot: same shot count, lengths, framing, and caption position. Only the
  brand, product, and words change. One video, not a blend, so nothing is guessed.
- Element picks (group = an element in ELEMENTS): videos that are strong on
  one thing, such as the captions. Optional, at most MAX_ELEMENTS in total.
  They change that one element inside the source's shots, never the shots.

After the decision, `python -m engine style RUN` writes RUN/style.json, which
the VideoClaw brief uses.
"""

import json
from pathlib import Path

ELEMENTS = {
    "hook": "Hook style",
    "script": "Script structure",
    "pacing": "Pacing and editing",
    "captions": "Captions and on-screen text",
    "messenger": "Messenger and delivery",
    "proof": "Proof moment",
    "cta": "Call to action",
    "sound": "Music and sound",
}
MIN_PRIMARY = 8
MAX_ELEMENTS = 2
PRIMARY_FIELDS = ("look", "copy_closely")
SHOT_FIELDS = ("at", "len", "framing", "screen")


def check_shots(shots) -> list:
    """A primary style's shots must come from watching it: measured times and what's in each shot."""
    if not shots or len(shots) < 2:
        return ["needs its shot list from `python -m engine watch` (shots.json), filled in. At least two shots."]
    problems = []
    for i, sh in enumerate(shots, start=1):
        missing = [k for k in SHOT_FIELDS if sh.get(k) in (None, "")]
        if missing:
            problems.append(f"shot {i} is missing {', '.join(missing)}.")
    return problems


def check_board(proposal: dict, run_folder=None) -> list:
    """Problems with a reference board, so it gives a real choice. With run_folder, every primary must play on the page."""
    problems = []
    if run_folder is not None:
        from . import media
        for o in [o for o in proposal.get("options", []) if o.get("group") == "primary"]:
            w = str(o.get("watch", "")) or media.find(run_folder, (o.get("sources") or [""])[0])
            if not w or not (media.file_for(run_folder, w) or media.sheet_for(run_folder, w)):
                problems.append(f"{o.get('id')}: no watched video to show. Watch it (python -m engine watch) and set \"watch\": \"<id>\" on the option, so the person can play it on the page.")
    options = proposal.get("options", [])
    primary = [o for o in options if o.get("group") == "primary"]
    if len(primary) < MIN_PRIMARY:
        problems.append(f"Only {len(primary)} primary styles. Offer at least {MIN_PRIMARY}.")
    for o in primary:
        f = o.get("fields", {})
        for k in PRIMARY_FIELDS:
            if not f.get(k):
                problems.append(f"{o.get('id')}: primary style needs '{k}'.")
        if len(o.get("sources", [])) != 1:
            problems.append(f"{o.get('id')}: a primary style is exactly one source video, so VideoClaw copies it closely. Move other videos to element picks.")
        problems += [f"{o.get('id')}: {x}" for x in check_shots(o.get("shots"))]
    groups = {o.get("group") for o in options if o.get("group") != "primary"}
    unknown = groups - set(ELEMENTS)
    if unknown:
        problems.append(f"Unknown element groups: {', '.join(sorted(unknown))}.")
    if len(groups & set(ELEMENTS)) < 3:
        problems.append("Offer element picks for at least three elements (for example hook, script, captions).")
    for o in options:
        if o.get("group") in ELEMENTS and not o.get("sources"):
            problems.append(f"{o.get('id')}: element pick needs the source video in 'sources'.")
    return problems


def resolve(proposal: dict, picks: list) -> dict:
    """Turn checkpoint picks into the style the brief uses. Exactly one primary."""
    by_id = {o["id"]: o for o in proposal.get("options", [])}
    missing = [p for p in picks if p not in by_id]
    if missing:
        raise ValueError(f"Picks not on the board: {', '.join(missing)}")
    chosen = [by_id[p] for p in picks]
    primary = [o for o in chosen if o.get("group") == "primary"]
    if len(primary) != 1:
        raise ValueError(f"Pick exactly one primary style. You picked {len(primary)}.")
    elements, seen = [], set()
    for o in chosen:
        g = o.get("group")
        if g == "primary":
            continue
        if g in seen:
            raise ValueError(f"Pick at most one video for {ELEMENTS.get(g, g)}.")
        if len(seen) >= MAX_ELEMENTS:
            raise ValueError(f"Pick at most {MAX_ELEMENTS} element borrows, so the video stays close to its source.")
        seen.add(g)
        elements.append({"element": g, "label": ELEMENTS.get(g, g), "title": o.get("title", ""),
                         "sources": o.get("sources", []), "take": o.get("fields", {}).get("take", o.get("why", ""))})
    p = primary[0]
    return {"primary": {"id": p["id"], "title": p.get("title", ""), "sources": p.get("sources", []),
                        "seconds": round(sum(float(x.get("len") or 0) for x in p.get("shots", [])), 2),
                        "shots": p.get("shots", []), **p.get("fields", {})},
            "elements": elements}


def build(run_folder) -> Path:
    folder = Path(run_folder)
    proposal = json.loads((folder / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
    state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    picks = state["stages"].get("cp3b", {}).get("picks", [])
    style = resolve(proposal, picks)
    out = folder / "style.json"
    out.write_text(json.dumps(style, indent=2) + "\n", encoding="utf-8")
    return out
