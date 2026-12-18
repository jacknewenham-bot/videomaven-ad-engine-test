"""The single brief VideoClaw acts on, written after checkpoint 3b.

Input (RUN/brief.json):
{
  "concept": {"id": "C1", "angle": "...", "avatar": "...", "awareness": "...", "desire": "...", "format": "...", "messenger": "..."},
  "offer": "what this ad promotes",
  "style": contents of RUN/style.json (one primary style, plus element picks),
  "script": {"hook": "...", "lines": ["...", "..."], "cta": "..."},
  "remake": [{"screen": "...", "text": "...", "said": "..."}, ...],
            one row per shot of the source video, in order: what our version shows,
            its on-screen text, and the line said. Shot timing and framing come
            from the source, so VideoClaw copies the video instead of guessing.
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
    shots = r.get("shots") or []
    remake = b.get("remake") or []
    if shots and len(remake) != len(shots):
        problems.append(f"remake needs one row per source shot: the source has {len(shots)} shots, the remake has {len(remake)}.")
    if remake and s.get("hook"):
        said = " ".join(str(r.get("said", "")) + " " + str(r.get("text", "")) for r in remake).lower()
        missing = [x for x in [s["hook"], *s.get("lines", []), s.get("cta", "")] if x and x.lower() not in said]
        if missing:
            problems.append("Every script line must sit in a remake shot, word for word, so VideoClaw doesn't guess. Not placed: " + "; ".join(missing))
    for i, row in enumerate(remake, start=1):
        if not row.get("screen"):
            problems.append(f"remake shot {i} needs 'screen' (what our version shows).")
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
    shots, remake = r.get("shots") or [], b.get("remake") or []
    lines += [
        "## 2. The video to copy",
        "",
        f"**{r.get('title', r.get('id', ''))}.** Remake this one video, shot for shot.",
        "",
        "- Source video: " + ", ".join(r["sources"]),
    ]
    if shots:
        lines.append(f"- Length: {r.get('seconds') or round(sum(float(x.get('len') or 0) for x in shots), 1)} seconds, {len(shots)} shots. Match both.")
    if r.get("look"):
        lines.append(f"- Look: {r['look']}")
    lines.append(f"- Copy closely: {r['copy_closely']}")
    lines.append("- Change only: the brand, the product, and the words. Keep shot order, shot lengths, framing, camera movement, and caption position.")
    if r.get("dont_copy"):
        lines.append(f"- Don't copy: {r['dont_copy']}")
    if shots:
        lines += ["", "### Remake map", "",
                  "| Shot | Time | Source: framing | Source: on screen | Ours: on screen | Ours: on-screen text | Ours: said |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for i, sh in enumerate(shots):
            ours = remake[i] if i < len(remake) else {}
            start, length = float(sh.get("at") or 0), float(sh.get("len") or 0)
            lines.append(f"| {i + 1} | {start:.1f}s to {start + length:.1f}s | {sh.get('framing', '')} | {sh.get('screen', '')} | "
                         f"{ours.get('screen', '')} | {ours.get('text', '')} | {ours.get('said', '')} |")
    if st.get("elements"):
        lines += ["", "**Borrowed elements.** These change one element inside the shots above. They never change the shots.", "",
                  "| Element | From | Take |", "| --- | --- | --- |"]
        lines += [f"| {e.get('label', e.get('element'))} | {', '.join(e.get('sources', []))} | {e.get('take', '')} |" for e in st["elements"]]
    lines += ["", "## 3. Script wording", ""]
    if b.get("remake"):
        lines += ["Every line below is already placed in a shot in the remake map. Use the map; this is the same script in order.", ""]
    lines += [f"**Hook:** {s['hook']}", ""]
    lines += [f"{i}. {line}" for i, line in enumerate(s["lines"], start=1)]
    if s.get("cta"):
        lines += ["", f"**Call to action:** {s['cta']}"]
    lines += ["", "## 4. Skill to apply", "", f"**{b['skill']}**: {b.get('skill_reason') or SKILLS[b['skill']]}"]
    if b.get("proof"):
        lines += ["", "## Proof to show", "", b["proof"]]
    if b.get("maker") == "videoclaw":
        lines += ["", "## Production", "", "VideoClaw makes this video from the remake map. Nothing is filmed or recorded by the brand."]
        assets = b.get("assets") or b.get("production")
        if assets:
            lines += ["", "## Brand assets to use", "", assets]
    else:
        if b.get("production"):
            lines += ["", "## Production", "", b["production"]]
        if b.get("assets"):
            lines += ["", "## Assets to use", "", b["assets"]]
    from .production import name_tool
    return name_tool("\n".join(lines) + "\n", b.get("tool") or "VideoClaw")


def prepare(run_folder, b: dict) -> dict:
    """The brief as VideoClaw gets it: brief.json plus the style picked at checkpoint 3b and who makes the video."""
    b = dict(b)
    style_file = Path(run_folder) / "style.json"
    if not b.get("style") and style_file.exists():
        b["style"] = json.loads(style_file.read_text(encoding="utf-8"))
    prod = Path(run_folder) / "production.json"
    if not b.get("maker") and prod.exists():
        b["maker"] = json.loads(prod.read_text(encoding="utf-8")).get("maker", "")
    from .production import tool_of
    b.setdefault("tool", tool_of(run_folder))
    return b


def build(run_folder, brief_json) -> Path:
    src = Path(brief_json)
    raw = src.read_text(encoding="utf-8")
    keep = Path(run_folder) / "brief.json"
    if src.resolve() != keep.resolve():
        keep.write_text(raw, encoding="utf-8")  # the final review compares against this copy
    b = prepare(run_folder, json.loads(raw))
    problems = validate(b)
    script = Path(run_folder) / "scripts" / f"{b.get('concept', {}).get('id', '')}.md"
    if script.exists():
        from . import rules
        res = rules.summarize(rules.check_script(script.read_text(encoding="utf-8"), b.get("maker") or rules.maker_of(run_folder)))
        problems += [f"Script breaks a skill rule ({r['skill']}): {r['rule']}. {r['fix']}" for r in res["blocking"]]
    if problems:
        raise ValueError("Brief problems:\n- " + "\n- ".join(problems))
    out = Path(run_folder) / "videoclaw-brief.md"
    out.write_text(to_markdown(b), encoding="utf-8")
    return out
