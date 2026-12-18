"""Assemble the run's outputs into one plan document.

Reads, if present, from the run folder:
  brand.md, research/building-blocks.md, research/complaints.md,
  concepts.json, scripts/*.md, and state.json decisions.
Writes plan.md beside them.
"""

import json
from pathlib import Path

from . import handoff
from .stages import STAGES


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def concept_table(concepts: list, picks: list) -> str:
    cols = ["id", "avatar", "problem", "desire", "awareness", "angle", "format", "messenger", "proof"]
    lines = ["| Test | " + " | ".join(c.title() for c in cols) + " |", "|" + " --- |" * (len(cols) + 1)]
    for c in concepts:
        mark = "Yes" if c.get("id") in picks else ""
        lines.append("| " + mark + " | " + " | ".join(str(c.get(k, "")).replace("|", "/") for k in cols) + " |")
    return "\n".join(lines)


def build(run_folder) -> Path:
    folder = Path(run_folder)
    state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    picks = state["stages"].get("cp3", {}).get("picks", [])
    parts = [f"# Ad plan: {state['brand']}", ""]
    if state.get("test"):
        parts += ["**Test run with dummy data.** Every interview, review, search, and video here was made up to test the WMA process. Don't use it for a real brand.", ""]
    if state.get("offer"):
        parts += [f"Offer: {state['offer']}." + (f" Market: {state['market']}." if state.get("market") else ""), ""]

    prod = folder / "production.json"
    if prod.exists():
        maker = json.loads(prod.read_text(encoding="utf-8")).get("maker", "both")
        parts += [{"videoclaw": "Video: VideoClaw makes it from the brief. Nothing filmed by the brand.",
                   "film": "Video: filmed by the brand, first cut by Claude.",
                   "both": "Video: VideoClaw and the brand's own filming."}.get(maker, ""), ""]
    parts += ["## Checkpoint decisions", "", "| Checkpoint | Decision | Reviewer | Picks | Reason |", "| --- | --- | --- | --- | --- |"]
    for s in STAGES:
        if s.kind == "checkpoint":
            st = state["stages"][s.id]
            parts.append(f"| {s.name} | {st.get('status', '')} | {st.get('reviewer', '')} | {', '.join(st.get('picks', []))} | {st.get('notes', '')} |")
    parts.append("")

    for title, rel in (("Brand brief", "brand.md"), ("Open social listening", "research/listening.md"), ("Building blocks", "research/building-blocks.md"), ("Where competitors lose", "research/complaints.md"), ("Where we win", "research/wins.md")):
        body = _read(folder / rel)
        if body:
            parts += [f"## {title}", "", body.split("\n", 1)[-1] if body.startswith("# ") else body, ""]

    final_md = _read(folder / "research" / "final-review.md")
    if final_md:
        parts += ["## Final review", "", final_md.split("\n", 1)[-1].strip(), ""]
    rules_md = _read(folder / "research" / "skill-rules.md")
    if rules_md:
        parts += ["## Skill rules check", "", rules_md.split("\n", 1)[-1].strip(), ""]

    vb = folder / "videoclaw-brief.md"
    if vb.exists():
        parts += ["## VideoClaw brief", "", vb.read_text(encoding="utf-8").split("\n", 1)[-1].strip(), ""]

    concepts_path = folder / "concepts.json"
    if concepts_path.exists():
        parts += ["## Concept matrix", "", concept_table(json.loads(concepts_path.read_text(encoding="utf-8")), picks), ""]

    from .review_final import plan_scripts
    scripts, _ = plan_scripts(folder)
    if scripts:
        parts += ["## Scripts", ""]
        for p in scripts:
            parts += [p.read_text(encoding="utf-8").strip().replace("\n# ", "\n### ").replace("# ", "### ", 1), ""]

    out = folder / "plan.md"
    from .production import name_tool, tool_of
    out.write_text(name_tool("\n".join(parts).rstrip() + "\n", tool_of(folder)), encoding="utf-8")
    st = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    st["exported"] = {"at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
                      "fingerprint": _run_fingerprint(folder)}
    (folder / "state.json").write_text(json.dumps(st, indent=2) + "\n", encoding="utf-8")
    handoff.build(folder)
    return out


def _run_fingerprint(folder: Path) -> str:
    """One hash of everything the plan is built from, so the end of the run can tell when plan.md is out of date."""
    import hashlib
    h = hashlib.sha256()
    st = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    h.update(json.dumps({k: v for k, v in st.get("stages", {}).items()}, sort_keys=True).encode())
    for f in [folder / "brief.json", folder / "style.json", folder / "concepts.json", *sorted((folder / "scripts").glob("*.md"))]:
        if f.exists():
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def is_current(run_folder) -> bool:
    """True when plan.md was exported from the run as it is now."""
    folder = Path(run_folder)
    if not (folder / "plan.md").exists():
        return False
    st = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    return (st.get("exported") or {}).get("fingerprint") == _run_fingerprint(folder)
