"""The reference board and the style pick at checkpoint 3b.

The board (RUN/proposals/cp3b.json) has two kinds of option:
- Primary styles (group "primary"): eight to 12 options, each a blend of
  videos from the research, described closely enough for the AI to copy.
- Element picks (group = an element in ELEMENTS): videos that are strong on
  one thing, such as the hook or the captions. Optional, up to one per element.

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
PRIMARY_FIELDS = ("blend", "look", "copy_closely")


def check_board(proposal: dict) -> list:
    """Problems with a reference board, so it gives a real choice."""
    problems = []
    options = proposal.get("options", [])
    primary = [o for o in options if o.get("group") == "primary"]
    if len(primary) < MIN_PRIMARY:
        problems.append(f"Only {len(primary)} primary styles. Offer at least {MIN_PRIMARY}.")
    for o in primary:
        f = o.get("fields", {})
        for k in PRIMARY_FIELDS:
            if not f.get(k):
                problems.append(f"{o.get('id')}: primary style needs '{k}'.")
        if len(o.get("sources", [])) < 2:
            problems.append(f"{o.get('id')}: a primary style blends at least two videos. List them in 'sources'.")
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
        seen.add(g)
        elements.append({"element": g, "label": ELEMENTS.get(g, g), "title": o.get("title", ""),
                         "sources": o.get("sources", []), "take": o.get("fields", {}).get("take", o.get("why", ""))})
    p = primary[0]
    return {"primary": {"id": p["id"], "title": p.get("title", ""), "sources": p.get("sources", []), **p.get("fields", {})},
            "elements": elements}


def build(run_folder) -> Path:
    folder = Path(run_folder)
    proposal = json.loads((folder / "proposals" / "cp3b.json").read_text())
    state = json.loads((folder / "state.json").read_text())
    picks = state["stages"].get("cp3b", {}).get("picks", [])
    style = resolve(proposal, picks)
    out = folder / "style.json"
    out.write_text(json.dumps(style, indent=2) + "\n")
    return out
