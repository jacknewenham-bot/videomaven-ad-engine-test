"""Make it pop: optional recommendations once the plan is done.

    python -m engine pop RUN

Reads what the run already knows (the findings from every watched video, the
source video's findings, the brief, the script, the style picks) and writes
RUN/research/pop.md plus RUN/visuals/pop.html: a short list of changes that
would make the video land harder, each with the evidence behind it.

Two kinds of recommendation:
- measured: the engine compares the brief with the references (hook length,
  pacing, the beat the references won on, buyer words the script doesn't use,
  what the references all do that the brief doesn't, sound-off text, the weak
  beat to fix, and a hook variant worth a second cut)
- from the analysis: Claude's own, written to RUN/pop.json as
  {"recommendations": [{"title", "why", "do"}]} after reading the research

Nothing here changes the plan. The person picks what to take, then "tweak the
script" or "tweak the plan" as usual. It's optional: the hand-off page offers it
as path 4.
"""

import json
import re
from collections import Counter
from pathlib import Path

from . import findings as fnd
from . import theme
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e
WORDS_PER_SECOND = 2.5
URGENCY = ("today", "now", "tonight", "this week", "ends", "only", "left", "first", "free", "before", "last", "limited", "while")


def _words(s: str) -> int:
    return len(re.findall(r"[\w']+", s or ""))


def _load(folder: Path) -> dict:
    j = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    brief = j(folder / "brief.json")
    style = brief.get("style") or j(folder / "style.json")
    own = j(folder / "pop.json")
    scripts = []
    if (folder / "scripts").exists():
        scripts = [p.read_text(encoding="utf-8") for p in sorted((folder / "scripts").glob("*.md"))]
    written = (folder / "videoclaw-brief.md").read_text(encoding="utf-8") if (folder / "videoclaw-brief.md").exists() else ""
    return {"brief": brief, "style": style, "own": own, "scripts": scripts, "written": written}


def _keys(text: str) -> set:
    return {w[:5] for w in re.findall(r"[a-z]{4,}", str(text).lower())}


def _beat_row(beat: str, brief: dict, rows: list, shots: list):
    """The remake row that carries a beat: the most words shared with the beat's text, extra weight when the source shot names the beat."""
    if not rows:
        return None
    want = _keys(beat) | _keys(brief.get(beat, "")) if isinstance(brief.get(beat), str) else _keys(beat)
    best, score = None, 0
    for i, r in enumerate(rows):
        src = shots[i] if i < len(shots) else {}
        text = " ".join(str(r.get(k, "")) for k in ("screen", "text", "said")) + " " + " ".join(str(src.get(k, "")) for k in ("screen", "text"))
        sc = len(want & _keys(text)) + (2 if beat.lower() in str(src.get("text", "")).lower() + str(src.get("screen", "")).lower() else 0)
        if sc > score:
            best, score = i, sc
    return best


def _primary_findings(items: list, style: dict) -> dict:
    p = style.get("primary") or {}
    srcs = set(p.get("sources", []))
    for i in items:
        f = i["findings"]
        if f and (f.get("source") in srcs or (p.get("id") and i["id"].lower().startswith(str(p["id"]).lower()))):
            return i
    return {}


def measured(folder: Path) -> list:
    """Recommendations the engine can back with numbers from the run."""
    d = _load(folder)
    brief, style = d["brief"], d["style"]
    script = brief.get("script") or {}
    items = fnd.load(folder)
    pats = fnd.patterns(items)
    done = [i for i in items if i["complete"]]
    primary = _primary_findings(items, style)
    pf = primary.get("findings", {}) if primary else {}
    # everything the video will be made from: the brief input, the written brief, the style picks, the scripts
    brief_text = " ".join([json.dumps(brief), d["written"], json.dumps(style), *d["scripts"]]).lower()
    recs = []

    # 1. Hook length against the references
    hook = script.get("hook", "")
    if hook and pats.get("hook_seconds"):
        secs = round(_words(hook) / WORDS_PER_SECOND, 1)
        if secs > pats["hook_seconds"] + 0.8:
            target = max(3, int(pats["hook_seconds"] * WORDS_PER_SECOND))
            recs.append({"area": "Hook", "title": f"Cut the hook to about {target} words",
                         "why": f"Your hook is {_words(hook)} words, about {secs}s said aloud. The references land theirs in {pats['hook_seconds']}s on average.",
                         "do": f"Keep the question, drop the setup. Something under {target} words, with the object on screen before the first word."})
        else:
            recs.append({"area": "Hook", "title": "Hook length is right", "ok": True,
                         "why": f"{_words(hook)} words, about {secs}s. The references average {pats['hook_seconds']}s.", "do": "Leave it."})

    # 2. The beat the references won on: is that shot already the longest?
    if pats.get("strongest_beats"):
        beat, n = pats["strongest_beats"][0]
        rows = brief.get("remake", [])
        shots = (style.get("primary") or {}).get("shots", [])
        why = f"{beat.capitalize()} was the strongest beat in {n} of {len(done)} references" + (f". In the source video: {str(pf.get('strongest_beat')).rstrip('.')}." if pf.get("strongest_beat") else ".")
        row = _beat_row(beat, brief, rows, shots)
        lens = [float(x.get("len") or 0) for x in shots]
        if row is not None and len(lens) == len(rows) and lens and lens[row] >= max(lens):
            recs.append({"area": "Beats", "title": f"The {beat} shot is already the longest", "ok": True,
                         "why": why + f" Shot {row + 1} carries it at {lens[row]:g}s, the longest in the remake map.", "do": "Leave it. Make sure the proof is shown, not said."})
        elif row is not None and len(lens) == len(rows) and lens:
            top = lens.index(max(lens))
            recs.append({"area": "Beats", "title": f"Give the {beat} shot more time",
                         "why": why + f" Shot {row + 1} carries it at {lens[row]:g}s, but shot {top + 1} runs longer at {lens[top]:g}s.",
                         "do": f"Move time from shot {top + 1} to shot {row + 1}, or swap which source shot each line sits on."})
        else:
            recs.append({"area": "Beats", "title": f"Give the {beat} beat the most screen time", "why": why,
                         "do": f"Make the {beat} beat the longest and the most checkable: shown, not said."})

    # 3. The weak beat to fix
    weak = Counter(str(i["findings"].get("weakest_beat", "")).split(":")[0].strip().lower() for i in done if i["findings"].get("weakest_beat"))
    if weak:
        beat, n = weak.most_common(1)[0]
        cta = script.get("cta", "")
        if beat == "offer" and cta and not any(w in cta.lower() for w in URGENCY):
            recs.append({"area": "Offer", "title": "Add a reason to act now",
                         "why": f"The offer was the weakest beat in {n} references, usually said fast with no reason to act. Your call to action: \"{cta}\"",
                         "do": "Add one concrete reason: a date, a count, what they get for going first. Keep it to one line."})
        else:
            recs.append({"area": beat.capitalize() or "Beats", "title": f"Don't repeat the references' weak {beat} beat",
                         "why": f"{beat.capitalize()} was the weakest beat in {n} references.",
                         "do": f"Read your {beat} line out loud. If it's the line you'd skip, it's the one to rewrite."})

    # 4. Buyer words the script doesn't use
    words = [w for w, _ in pats.get("buyer_words", [])]
    unused = [w for w in dict.fromkeys(words) if w.lower() not in brief_text]
    if unused:
        recs.append({"area": "Words", "title": "Use the words buyers used",
                     "why": f"Heard in the references and reviews, missing from the script: {', '.join(repr(w) for w in unused[:5])}.",
                     "do": "Put one of them in the hook or the problem line, word for word. Buyers recognize their own words faster than yours."})

    # 5. What the references all do that the brief doesn't mention
    def _mentioned(phrase):
        keys = [k for k in re.findall(r"[a-z]{4,}", phrase.lower()) if k not in ("first", "with", "every", "their", "that", "this")]
        return all(k[:5] in brief_text for k in keys[:2]) if keys else True
    missing = [(c, n) for c, n in pats.get("copy", []) if n >= 2 and not _mentioned(c)]
    for c, n in missing[:2]:
        recs.append({"area": "Pattern", "title": f"Add: {c}", "why": f"{n} of {len(done)} references do this. The brief doesn't mention it.",
                     "do": "Fold it into the remake map row where it belongs, not as a new shot."})

    # 6. Pacing against the source
    src_shots = len((style.get("primary") or {}).get("shots", []))
    rows = brief.get("remake", [])
    if src_shots and rows and len(rows) < src_shots:
        recs.append({"area": "Pacing", "title": f"Match the source's {src_shots} shots",
                     "why": f"The source video has {src_shots} shots. The remake map has {len(rows)} rows, so the cut will feel slower than the video you chose.",
                     "do": "Split the longest row in two, same line, new angle. Or accept the slower cut on purpose and say so in the brief."})
    elif pats.get("cuts_per_10s") and primary and primary["info"].get("cuts_per_10s") is not None:
        recs.append({"area": "Pacing", "title": "Pacing", "ok": True,
                     "why": f"Source video: {primary['info']['cuts_per_10s']} cuts per 10s. References average {pats['cuts_per_10s']}.", "do": "Copy the source's timing row for row."})

    # 7. Sound off
    if rows:
        blank = [i + 1 for i, r in enumerate(rows) if not str(r.get("text", "")).strip()]
        if blank:
            recs.append({"area": "Sound off", "title": f"Put text on shot{'s' if len(blank) > 1 else ''} {', '.join(map(str, blank))}",
                         "why": "Most feed views are muted. Every remake row needs an on-screen line that carries the point without sound.",
                         "do": "Three to five words per shot, low center, word by word if the source does that."})
        else:
            recs.append({"area": "Sound off", "title": "Every shot has text", "ok": True, "why": f"All {len(rows)} rows carry an on-screen line.", "do": "Check the first one reads in under a second."})

    # 8. A hook variant worth a second cut
    used = str(pf.get("hook_type") or "").lower()
    others = [(h, n) for h, n in pats.get("hook_types", []) if h != used]
    if others:
        h, n = others[0]
        recs.append({"area": "Variant", "title": f"Second cut: swap the first shot for a {h} hook",
                     "why": f"Your source opens with {used or 'its own hook'}. {h.capitalize()} worked in {n} reference{'s' if n != 1 else ''}. Only the first shot changes, so it's a cheap second cut and a clean test.",
                     "do": "Same remake map from row 2. Launch both in the same campaign and let the hook rate decide."})

    # 9. Don't copy
    dont = pf.get("dont_copy") or []
    if dont:
        recs.append({"area": "Source", "title": "Not from the source", "ok": True,
                     "why": "Copy the structure and timing, never these: " + ", ".join(dont) + ".", "do": "Check the final cut against this list before launch."})
    return recs


def own(folder: Path) -> list:
    d = _load(folder)["own"]
    out = []
    for r in d.get("recommendations", []) if isinstance(d, dict) else []:
        if r.get("title"):
            out.append({"area": r.get("area", "From the analysis"), "title": r["title"], "why": r.get("why", ""), "do": r.get("do", "")})
    return out


def markdown(folder: Path, m: list, o: list, brand: str) -> str:
    lines = [f"# {brand}: make it pop", "", "Optional. Each line says what to change, the evidence, and the move. Take what you want, then tweak the script or the plan as usual.", ""]
    todo = [r for r in m if not r.get("ok")]
    fine = [r for r in m if r.get("ok")]
    if o:
        lines += ["## From the analysis", ""]
        lines += [f"- **{r['title']}** ({r['area']}). {r['why']} Do: {r['do']}" for r in o] + [""]
    if todo:
        lines += ["## Measured against the references", ""]
        lines += [f"- **{r['title']}** ({r['area']}). {r['why']} Do: {r['do']}" for r in todo] + [""]
    if fine:
        lines += ["## Already right", ""] + [f"- {r['title']}: {r['why']}" for r in fine] + [""]
    if not (todo or o):
        lines += ["Nothing to add. The brief already matches what the references do.", ""]
    return "\n".join(lines)


def page(folder: Path, run: Run, m: list, o: list) -> str:
    state = run._load()
    brand = state.get("brand", "")
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))
    todo = [r for r in m if not r.get("ok")]
    fine = [r for r in m if r.get("ok")]

    def card(r, n):
        return (f"<div class='card lift' style='display:flex;flex-direction:column;gap:8px'><div class='kicker' style='display:flex;gap:10px;align-items:center'><span class='pill teal'>{n}</span><span class='label'>{_e(r['area'])}</span></div>"
                f"<h3 style='margin:0'>{_e(r['title'])}</h3><p class='muted' style='margin:0'>{_e(r['why'])}</p><p style='margin:0'><b>Do:</b> {_e(r['do'])}</p></div>")
    own_html = "".join(card(r, f"A{i+1}") for i, r in enumerate(o))
    todo_html = "".join(card(r, f"M{i+1}") for i, r in enumerate(todo))
    fine_html = "".join(f"<li><b>{_e(r['title'])}.</b> {_e(r['why'])}</li>" for r in fine)
    n = len(o) + len(todo)
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Make it pop</span><span class="pill">optional</span><span class="pill">{n} change{'s' if n != 1 else ''} worth weighing</span></div>
  <h1 data-enter="2">Make the video land harder</h1>
  <p class="lead" data-enter="3">The plan is done. These are the changes the research argues for, each with its evidence. Take what you want, skip the rest, then tweak the script or the plan as usual.</p>
</div></section>
{"<section><div class='wrap'><div class='section-head'><h2>From the analysis</h2><p class='muted'>What Claude saw across the research that the numbers alone don't show.</p></div><div class='grid c3'>" + own_html + "</div></div></section>" if o else ""}
{"<section><div class='wrap'><div class='section-head'><h2>Measured against the references</h2><p class='muted'>The brief compared with the " + str(len([i for i in fnd.load(folder) if i['complete']])) + " videos watched.</p></div><div class='grid c3'>" + todo_html + "</div></div></section>" if todo else ""}
{"<section><div class='wrap'><div class='section-head'><h2>Already right</h2></div><ul>" + fine_html + "</ul></div></section>" if fine else ""}
{"<section><div class='wrap'><div class='card tint'><p class='lead' style='margin:0'>Nothing to add. The brief already matches what the references do.</p></div></div></section>" if not (todo or o) else ""}
<section><div class="wrap"><div class="card tint next-up"><div><span class="label">Taking one?</span><p class="lead" style="margin:4px 0 0">Script changes: say "Change the hook to …" in the chat. Plan changes: go back to the checkpoint that owns it. Nothing here is applied until you say so.</p></div><div class="btn-row"><a class="btn" href="../handoff.html">Hand-off</a><a class="btn" href="findings.html">Findings</a></div></div></div></section>"""
    return theme.page(f"{brand}: make it pop", body, brand=brand, crumb="Make it pop", progress=progress, home="../journey.html", demo=run.is_demo())


def build(run_folder) -> dict:
    folder = Path(run_folder)
    run = Run(folder)
    m, o = measured(folder), own(folder)
    brand = run._load().get("brand", "")
    (folder / "research").mkdir(exist_ok=True)
    (folder / "visuals").mkdir(exist_ok=True)
    md = folder / "research" / "pop.md"
    html = folder / "visuals" / "pop.html"
    md.write_text(markdown(folder, m, o, brand), encoding="utf-8")
    html.write_text(page(folder, run, m, o), encoding="utf-8")
    return {"md": md, "html": html, "measured": len([r for r in m if not r.get("ok")]), "own": len(o), "ok": len([r for r in m if r.get("ok")])}
