"""The single brief VideoClaw acts on, written after checkpoint 3.

Input (RUN/brief.json):
{
  "concept": {"id": "C1", "angle": "...", "avatar": "...", "awareness": "...", "desire": "...", "format": "...", "messenger": "..."},
  "offer": "what this ad promotes",
  "style": contents of RUN/style.json (one primary style, plus element picks),
  "script": {"hook": "...", "lines": ["...", "..."], "cta": "..."},
  "skill": "meta-ad-copy",          one of meta-ad-concepts, meta-ad-copy
  "skill_reason": "...",
  "production": "who's on camera, voice, footage",
  "proof": "...",
  "length": "20 seconds"
}
Exactly one concept, one primary style, and one skill. That's the point: a narrow direction.
If "style" is missing, the brief reads RUN/style.json.
"""

import json
from pathlib import Path

SKILLS = {"meta-ad-concepts": "Concept still needs shaping (avatar, angle, messenger)",
          "meta-ad-copy": "Concept is set; write and tighten the script and ad copy"}


def validate(b: dict) -> list:
    problems = []
    st = b.get("style") or {}
    if isinstance(b.get("concept"), list) or isinstance(st.get("primary"), list):
        return ["One concept and one primary style only."]
    c, r, s = b.get("concept") or {}, st.get("primary") or {}, b.get("script") or {}
    for k in ("id", "angle", "avatar", "format"):
        if not c.get(k):
            problems.append(f"concept.{k} is missing")
    for k in ("sources", "copy_closely"):
        if not r.get(k):
            problems.append(f"style.primary.{k} is missing")
    groups = [e.get("element") for e in st.get("elements", [])]
    if len(groups) != len(set(groups)):
        problems.append("At most one element pick per element.")
    if not s.get("hook") or not s.get("lines"):
        problems.append("script needs a hook and at least one line")
    if b.get("skill") not in SKILLS:
        problems.append(f"skill must be one of: {', '.join(SKILLS)}")
    return problems


def to_markdown(b: dict) -> str:
    c, s = b["concept"], b["script"]
    st = b["style"]
    r = st["primary"]
    lines = [
        f"# VideoClaw brief: {c['id']}",
        "",
        "One concept, one primary style, one script, one skill.",
        "",
        "## 1. The video concept",
        "",
        f"**{c['angle']}**",
        "",
        "| Avatar | Awareness | Desire | Format | Messenger | Length |",
        "| --- | --- | --- | --- | --- | --- |",
        f"| {c.get('avatar', '')} | {c.get('awareness', '')} | {c.get('desire', '')} | {c.get('format', '')} | {c.get('messenger', '')} | {b.get('length', '')} |",
        "",
    ]
    if b.get("offer"):
        lines += ["**Offer:** " + b["offer"], ""]
    lines += [
        "## 2. The style to copy",
        "",
        f"**Primary style: {r.get('title', r.get('id', ''))}.** Copy this closely.",
        "",
        "- Built from: " + ", ".join(r["sources"]),
    ]
    if r.get("blend"):
        lines.append(f"- The blend: {r['blend']}")
    if r.get("look"):
        lines.append(f"- Look: {r['look']}")
    lines.append(f"- Copy closely: {r['copy_closely']}")
    if r.get("dont_copy"):
        lines.append(f"- Don't copy: {r['dont_copy']}")
    if st.get("elements"):
        lines += ["", "**Borrow one element from each of these. The primary style wins any conflict.**", "",
                  "| Element | From | Take |", "| --- | --- | --- |"]
        lines += [f"| {e.get('label', e.get('element'))} | {', '.join(e.get('sources', []))} | {e.get('take', '')} |" for e in st["elements"]]
    lines += ["", "## 3. Script wording", "", f"**Hook:** {s['hook']}", ""]
    lines += [f"{i}. {line}" for i, line in enumerate(s["lines"], start=1)]
    if s.get("cta"):
        lines += ["", f"**Call to action:** {s['cta']}"]
    lines += ["", "## 4. Skill to apply", "", f"**{b['skill']}**: {b.get('skill_reason') or SKILLS[b['skill']]}"]
    if b.get("proof"):
        lines += ["", "## Proof to show", "", b["proof"]]
    if b.get("production"):
        lines += ["", "## Production", "", b["production"]]
    return "\n".join(lines) + "\n"


def build(run_folder, brief_json) -> Path:
    b = json.loads(Path(brief_json).read_text())
    style_file = Path(run_folder) / "style.json"
    if not b.get("style") and style_file.exists():
        b["style"] = json.loads(style_file.read_text())
    problems = validate(b)
    if problems:
        raise ValueError("Brief problems:\n- " + "\n- ".join(problems))
    out = Path(run_folder) / "videoclaw-brief.md"
    out.write_text(to_markdown(b))
    return out
