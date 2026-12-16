"""The single brief VideoClaw acts on, written after checkpoint 3.

Input (RUN/brief.json):
{
  "concept": {"id": "C1", "angle": "...", "avatar": "...", "awareness": "...", "desire": "...", "format": "...", "messenger": "..."},
  "offer": "what this ad promotes",
  "reference": {"url": "...", "advertiser": "...", "what_to_model": "...", "what_not_to_copy": "..."},
  "script": {"hook": "...", "lines": ["...", "..."], "cta": "..."},
  "skill": "meta-ad-copy",          one of meta-ad-concepts, meta-ad-copy
  "skill_reason": "...",
  "production": "who's on camera, voice, footage",
  "proof": "...",
  "length": "20 seconds"
}
Exactly one concept, one reference, and one skill. That's the point: a narrow direction.
"""

import json
from pathlib import Path

SKILLS = {"meta-ad-concepts": "Concept still needs shaping (avatar, angle, messenger)",
          "meta-ad-copy": "Concept is set; write and tighten the script and ad copy"}


def validate(b: dict) -> list:
    problems = []
    if isinstance(b.get("concept"), list) or isinstance(b.get("reference"), list):
        return ["One concept and one reference only."]
    c, r, s = b.get("concept") or {}, b.get("reference") or {}, b.get("script") or {}
    for k in ("id", "angle", "avatar", "format"):
        if not c.get(k):
            problems.append(f"concept.{k} is missing")
    for k in ("url", "what_to_model"):
        if not r.get(k):
            problems.append(f"reference.{k} is missing")
    if not s.get("hook") or not s.get("lines"):
        problems.append("script needs a hook and at least one line")
    if b.get("skill") not in SKILLS:
        problems.append(f"skill must be one of: {', '.join(SKILLS)}")
    return problems


def to_markdown(b: dict) -> str:
    c, r, s = b["concept"], b["reference"], b["script"]
    lines = [
        f"# VideoClaw brief: {c['id']}",
        "",
        "One concept, one reference, one script, one skill.",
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
        "## 2. The reference to model",
        "",
        f"- Link: {r['url']}" + (f" ({r['advertiser']})" if r.get("advertiser") else ""),
        f"- Model: {r['what_to_model']}",
    ]
    if r.get("what_not_to_copy"):
        lines.append(f"- Don't copy: {r['what_not_to_copy']}")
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
    problems = validate(b)
    if problems:
        raise ValueError("Brief problems:\n- " + "\n- ".join(problems))
    out = Path(run_folder) / "videoclaw-brief.md"
    out.write_text(to_markdown(b))
    return out
