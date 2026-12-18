"""Hard checks for the two Meta skills, so the output follows them instead of loosely echoing them.

    ./wma rules RUN            check concepts.json and every script in RUN/scripts/
    ./wma rules RUN --script RUN/scripts/C1.md

Each rule names the skill section it comes from. `done concepts` and `done copy`
refuse to close the stage until every rule passes. Warnings are judgment calls:
show them to the user, but they don't block.
"""

import json
import re
from pathlib import Path

from . import diversity

AWARENESS = ("problem", "solution", "product", "most")  # direct response lives in the top 10%: no "unaware"
DESIRES = ("enjoying life", "staying alive", "food and drink", "freedom from fear", "freedom from pain", "sexual companionship",
           "romance", "comfortable living", "winning", "being superior", "status", "protecting loved ones", "social approval",
           "tranquility", "power", "health", "saving money", "saving time", "freedom")
EDUCATION_DESTINATIONS = ("vsl", "webinar", "sales page", "landing page", "quiz", "article", "advertorial", "video")
CONCEPT_FIELDS = ("id", "avatar", "problem", "desire", "awareness", "beliefs", "angle", "offer", "format", "messenger",
                  "visual", "proof", "destination", "source")
BEATS = ("hook", "problem", "transformation", "proof", "answer", "logistics", "act now")
CTA_BUTTONS = ("book now", "get quote", "see details", "learn more", "shop now", "subscribe", "sign up", "get offer",
               "order now", "apply now", "contact us", "download", "get started")
INTRO_OPENERS = ("hi", "hey", "hello", "my name", "i'm ", "i am ", "welcome", "today i", "in this video", "we are", "at our")
LOOP_SIGNS = ("?", "why", "how", "what", "this is", "mistake", "stop", "never", "most ", "nobody", "secret", "check", "you ")
VAGUE_OFFER = ("great", "amazing", "high quality", "best", "quality", "premium", "learn more")
HOOK_MAX_WORDS = 14  # about two seconds spoken


def _r(ok, rule, where, fix="", block=True):
    return {"ok": bool(ok), "rule": rule, "skill": where, "fix": "" if ok else fix, "block": block}


# ---------- concepts (meta-ad-concepts) ----------

def check_concept(c: dict) -> list:
    out = []
    cid = c.get("id", "?")
    missing = [f for f in CONCEPT_FIELDS if not str(c.get(f, "")).strip()]
    out.append(_r(not missing, "Every matrix column filled", "meta-ad-concepts: Output",
                  f"{cid}: fill {', '.join(missing)}. 'source' says which buyer research the angle came from."))
    aw = str(c.get("awareness", "")).lower()
    out.append(_r(any(a in aw for a in AWARENESS) and "unaware" not in aw, "Awareness is a Schwartz level in the top 10% (not unaware)",
                  "meta-ad-concepts: Step 2", f"{cid}: set awareness to problem, solution, product, or most aware."))
    out.append(_r(any(d in str(c.get("desire", "")).lower() for d in DESIRES), "Desire is a core human desire (Life Force 8 or the 16)",
                  "meta-ad-concepts: Step 3, level 3", f"{cid}: name the desire, for example enjoying life, social approval, or tranquility.",
                  block=False))
    beliefs = [b for b in re.split(r"[;\n]|\d\)", str(c.get("beliefs", ""))) if b.strip()]
    dest = str(c.get("destination", "")).lower()
    needs_edu = len(beliefs) >= 2
    out.append(_r(not needs_edu or any(e in dest for e in EDUCATION_DESTINATIONS),
                  "Two or more beliefs to shift go to an education step, not straight to a booking or product page",
                  "meta-ad-concepts: Step 2, beliefs to shift",
                  f"{cid}: {len(beliefs)} beliefs to shift. Send it to a VSL, sales page, or webinar, or cut it to one belief."))
    offer = str(c.get("offer", "")).lower()
    out.append(_r(offer and not any(v == offer.strip() or offer.startswith(v + " ") for v in VAGUE_OFFER),
                  "Offer is specific: a reason to move now", "meta-ad-concepts: Step 2, offer",
                  f"{cid}: make the offer concrete (what they get, by when, at what price or risk)."))
    out.append(_r(len(c.get("variations", [])) >= 2, "Two or three planned variations of the same idea", "meta-ad-concepts: Output",
                  f"{cid}: list two or three variations (hooks, messengers, or visual treatments)."))
    out.append(_r(str(c.get("hook", "")).strip() and str(c.get("hook_line", "")).strip(),
                  "Hook type (a label from labels.json) and the opening line, in buyer words", "meta-ad-concepts: Output (WMA labels)",
                  f"{cid}: set 'hook' to one of the hook labels and 'hook_line' to the first words said or shown. The report and scorecard match on it.",
                  block=False))
    return out


def check_concepts(concepts: list) -> list:
    out = []
    for c in concepts:
        out += check_concept(c)
    d = diversity.check(concepts)
    out.append(_r(not d["variations"], "Every concept passes the diversity test", "meta-ad-concepts: Step 3, diversity test",
                  "Variations, not concepts: " + ", ".join(f"{v['id']} = {v['same_as']}" for v in d["variations"])))
    out.append(_r(not d["gaps"], "Batch spread: 5 to 10 concepts, 3 desires, 2 awareness levels, 2 personas, 3 formats",
                  "meta-ad-concepts: Output, targets", " ".join(d["gaps"])))
    return out


# ---------- scripts (meta-ad-copy) ----------

def _sections(text: str) -> dict:
    parts, cur = {}, "_head"
    for line in text.splitlines():
        m = re.match(r"^##\s+(.*)", line)
        if m:
            cur = m.group(1).strip().lower()
            parts[cur] = []
        else:
            parts.setdefault(cur, []).append(line)
    return parts


def _find(parts: dict, *names) -> list:
    for k, v in parts.items():
        if any(k.startswith(n) for n in names):
            return v
    return []


def _numbered(lines) -> list:
    return [re.sub(r"^\s*\d+\.\s*", "", l).strip() for l in lines if re.match(r"^\s*\d+\.\s*\S", l)]


def _bullets(lines) -> list:
    return [l.strip()[2:].strip() for l in lines if l.strip().startswith("- ") and l.strip()[2:].strip()]


def _table(lines) -> list:
    rows = [l for l in lines if l.strip().startswith("|")]
    if len(rows) < 2:
        return []
    head = [h.strip().lower() for h in rows[0].strip().strip("|").split("|")]
    out = []
    for r in rows[2:]:
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        out.append(dict(zip(head, cells + [""] * (len(head) - len(cells)))))
    return out


def _field(head_lines, name) -> str:
    for l in head_lines:
        m = re.match(rf"^\s*-\s*{name}[^:]*:\s*(.*)$", l, re.I)
        if m:
            return m.group(1).strip()
    return ""


# Asking someone to film, shoot, or record. Not "a track record", "recorded sales", or "record-breaking".
FILM_ASK = re.compile(r"\b(film(ing|ed)?|shoot(ing)?|shot on|record(ing)?)\b(?!\s*(of|-breaking|breaking|high|low|sales|number))", re.I)
FILM_OK = re.compile(r"\btrack record\b|\brecord (high|low|year|month|sales|number)|\bon record\b|\bfor the record\b|\brecordings? of (sales|customer)", re.I)


def asks_to_film(line: str) -> bool:
    return bool(FILM_ASK.search(line)) and not FILM_OK.search(line)


def check_script(text: str, maker: str = "both") -> list:
    p = _sections(text)
    head = p.get("_head", [])
    out = []
    title = next((l for l in head if l.startswith("# ")), "")
    cid = title[2:].split(":")[0].strip() if title else ""
    fields = {k: _field(head, k) for k in ("avatar", "problem", "awareness", "offer", "messenger", "ad name", "for")}
    missing = [k for k, v in fields.items() if not v]
    out.append(_r(title and ":" in title and not missing, "Concept ID, angle, avatar, awareness, offer, who it's for, messenger, and ad name set before writing",
                  "meta-ad-copy: intro and Script output format", "Fill: " + ", ".join(missing or ["title '# C1: angle'"])))
    ad = fields["ad name"]
    out.append(_r(ad.startswith(cid) and len(ad.split("_")) >= 4, "Ad name follows concept_avatar_format_hook", "meta-ad-copy: Script output format",
                  f"Name it {cid}_<avatar>_<format>_<hook>."))
    fit = fields["for"].lower()
    out.append(_r(bool(re.search(r"\b(not for|isn'?t for|is not for|not a fit|not right for|skip (it )?if)\b", fit)),
                  "Names who it's for and who it's not for", "meta-ad-copy: lead-gen quality",
                  "Add '- For / not for: <who it's for>; not for <who to filter out>'."))

    hooks = _numbered(_find(p, "hook"))
    out.append(_r(len(hooks) >= 5, "At least five hooks", "meta-ad-copy: The hook", f"Write {5 - len(hooks)} more hooks."))
    intros = [h for h in hooks if h.lower().startswith(INTRO_OPENERS)]
    out.append(_r(not intros, "No hook introduces the speaker or gives backstory", "meta-ad-copy: The hook", "Rewrite: " + "; ".join(intros)))
    long = [h for h in hooks if len(h.split()) > HOOK_MAX_WORDS]
    out.append(_r(not long, f"Every hook lands in about two seconds ({HOOK_MAX_WORDS} words or fewer)", "meta-ad-copy: The hook",
                  "Shorten: " + "; ".join(long)))
    flat = [h for h in hooks if not any(s in (" " + h.lower() + " ") for s in LOOP_SIGNS) and not re.search(r"\d|,", h)]
    out.append(_r(not flat, "Every hook opens a question (a loop, a number, a callout, a mistake, or a surprise)", "meta-ad-copy: The hook",
                  "These don't open a loop: " + "; ".join(flat), block=False))

    rows = _table(_find(p, "script"))
    beat_col = "beat" if rows and "beat" in rows[0] else None
    out.append(_r(rows and beat_col, "Script table has Time, Beat, Voiceover, On-screen text, and Visual", "meta-ad-copy: Script output format",
                  "Use the script table from templates/script.md, with a Beat on every row."))
    if rows and beat_col:
        beats = [r[beat_col].lower() for r in rows]
        idx = [next((i for i, b in enumerate(BEATS) if b in x), -1) for x in beats]
        unknown = [beats[i] for i, v in enumerate(idx) if v < 0]
        out.append(_r(not unknown, "Every row is a named beat", "meta-ad-copy: The order of persuasion",
                      f"Use these beats: {', '.join(BEATS)}. Unknown: {', '.join(unknown)}"))
        known = [v for v in idx if v >= 0]
        in_order = all(a <= b or BEATS[b] == "answer" or BEATS[a] == "answer" for a, b in zip(known, known[1:]))
        out.append(_r(known and BEATS[known[0]] == "hook" and in_order,
                      "Beats follow the order: hook, problem, transformation, proof, answers, logistics, act now",
                      "meta-ad-copy: The order of persuasion", "Reorder: " + " > ".join(beats)))
        for need in ("problem", "proof", "act now"):
            out.append(_r(any(BEATS[v] == need for v in known), f"Script has a {need} beat", "meta-ad-copy: The order of persuasion",
                          f"Add a {need} row."))
        empty = [r.get("time", "?") for r in rows if not (r.get("voiceover") or r.get("on-screen text")) or not r.get("visual or b-roll", r.get("visual", ""))]
        out.append(_r(not empty, "Every row has words and a visual", "meta-ad-copy: The hook (line, visual, and text work together)",
                      "Fill rows: " + ", ".join(empty)))

    proof = _bullets(_find(p, "proof"))
    out.append(_r(proof, "At least one piece of checkable proof", "meta-ad-copy: Proof is not optional", "List the proof and where it appears."))
    cb = [r for r in _table(_find(p, "objections")) if all(r.get(k) for k in r)]
    out.append(_r(cb, "Copyboarding: each claim's objection answered right after", "meta-ad-copy: Copyboarding",
                  "Fill the claim, objection, and answer table."))
    out.append(_r(_bullets(_find(p, "reason to act")), "A real reason to act now", "meta-ad-copy: The order of persuasion, step 7",
                  "Add the reason to act now."))
    words = [w for w in _bullets(_find(p, "buyer words")) if w.strip(' "\u201c\u201d\'')]  # a blank template line is not a phrase
    spoken = " ".join(r.get("voiceover", "") + " " + r.get("on-screen text", "") for r in rows).lower() + " " + " ".join(hooks).lower()
    unused = [w for w in words if w.strip('"\u201c\u201d').lower() not in spoken]
    out.append(_r(words and not unused, "The problem is in the buyer's own words, used in the hooks or script", "meta-ad-copy: Final checks",
                  ("Add '## Buyer words used' with real quotes from the research." if not words else "Not used in hooks or script: " + "; ".join(unused))))

    prim = _numbered(_find(p, "primary text"))
    heads = _numbered(_find(p, "headline"))
    desc = _numbered(_find(p, "description"))
    out.append(_r(len(prim) >= 5 and len(heads) >= 5 and len(desc) >= 5, "Five primary texts, five headlines, five descriptions",
                  "meta-ad-copy: Meta ad fields", f"Have {len(prim)}, {len(heads)}, {len(desc)}."))
    longh = [h for h in heads if len(h) > 40]
    out.append(_r(not longh, "Headlines under about 40 characters", "meta-ad-copy: Meta ad fields", "Shorten: " + "; ".join(longh)))
    cta = re.search(r"CTA button:\s*(.+)", text, re.I)
    out.append(_r(cta and any(b in cta.group(1).lower() for b in CTA_BUTTONS), "CTA button matches a real Meta button and the next step",
                  "meta-ad-copy: Meta ad fields", f"Pick one: {', '.join(b.title() for b in CTA_BUTTONS)}."))
    var = _bullets(_find(p, "variations"))
    out.append(_r(len(var) >= 3 and any("static" in v.lower() for v in var), "Three or more variations, including a static",
                  "meta-ad-copy: Creative specs", "List the variations: change the visuals, not just the hook, and include a static."))
    dashes = re.findall(r"\u2014| -- |(?<!\d)\s*\u2013\s*(?!\d)", text)  # an en dash in a number range (397\u2013488) is fine
    out.append(_r(not dashes, "No em dashes", "meta-ad-copy: Final checks", f"Remove {len(dashes)} dash(es)."))
    if maker == "videoclaw":
        film = [l.strip() for l in text.splitlines() if asks_to_film(l) and not l.lstrip().startswith("#")]
        out.append(_r(not film, "No filming asks: VideoClaw makes this video", "production: maker videoclaw",
                      "Remove: " + "; ".join(film[:3])))
    return out


def summarize(results: list) -> dict:
    blocking = [r for r in results if not r["ok"] and r["block"]]
    warnings = [r for r in results if not r["ok"] and not r["block"]]
    return {"passed": sum(r["ok"] for r in results), "total": len(results), "blocking": blocking, "warnings": warnings}


def report(name: str, results: list) -> str:
    s = summarize(results)
    lines = [f"## {name}: {s['passed']} of {s['total']} rules pass", "", "| | Rule | Skill | Fix |", "| --- | --- | --- | --- |"]
    for r in results:
        mark = "pass" if r["ok"] else ("FAIL" if r["block"] else "warn")
        lines.append(f"| {mark} | {r['rule']} | {r['skill']} | {r['fix']} |")
    return "\n".join(lines) + "\n"


def maker_of(run_folder) -> str:
    prod = Path(run_folder) / "production.json"
    try:
        return json.loads(prod.read_text(encoding="utf-8")).get("maker", "both") if prod.exists() else "both"
    except ValueError:
        return "both"


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s$%.,']", " ", str(t).lower().replace("\u2019", "'"))).strip()


def research_text(run_folder) -> str:
    """Everything the run actually heard: research files, watched videos' findings and transcripts, the brand brief."""
    folder = Path(run_folder)
    files = [folder / "brand.md"] + [f for f in (folder / "research").rglob("*") if f.is_file() and f.suffix in (".md", ".csv", ".json", ".txt", ".srt", ".vtt")]
    return _norm(" ".join(f.read_text(encoding="utf-8", errors="ignore") for f in files
                          if f.exists() and f.name not in ("skill-rules.md", "final-review.md", "findings.md")))


def check_sources(text: str, corpus: str) -> list:
    """Buyer words and quoted proof must come from the research, word for word. Nothing invented."""
    p = _sections(text)
    words = [w.strip(' "\u201c\u201d\'') for w in _bullets(_find(p, "buyer words"))]
    # Anything in quotes of three words or more, anywhere people will read or hear it, is someone's words and must be real.
    skip = ("variations", "lint notes", "buyer words")
    copy_lines = [l for k, ls in p.items() if k != "_head" and not any(x in k for x in skip) for l in ls]
    quotes = [q.strip() for l in copy_lines for q in re.findall(r"[\"\u201c]([^\"\u201d]+)[\"\u201d]", l)
              if len(re.findall(r"[\w']+", q)) >= 3]
    missing = [q for q in [w for w in words if w] + quotes if _norm(q) and _norm(q) not in corpus]
    return [_r(not missing, "Buyer words and every quote in the copy come from the research, word for word", "meta-ad-copy: never invent quotes",
               "Not found in the run's research: " + "; ".join(f'"{q}"' for q in missing[:4]) + ". Use the exact words from an interview, review, call, or video, or remove them.")]


def check_pace(brief: dict) -> list:
    """Each line said in a shot fits the shot's length, at the source video's own speaking pace."""
    shots = ((brief.get("style") or {}).get("primary") or {}).get("shots") or []
    rows = brief.get("remake") or []
    if not shots or len(shots) != len(rows):
        return []
    said_src = [(str(x.get("said", "")), float(x.get("len") or 0)) for x in shots if str(x.get("said", "")).strip()]
    words = sum(len(re.findall(r"[\w']+", t)) for t, _ in said_src)
    secs = sum(l for _, l in said_src)
    pace = round(words / secs, 1) if words and secs else 2.5
    src = "the source video's own pace" if words and secs else "a default, since the source shots have no words in shots.json"
    long = []
    for i, (r, sh) in enumerate(zip(rows, shots), 1):
        n = len(re.findall(r"[\w']+", str(r.get("said", ""))))
        room = pace * float(sh.get("len") or 0)
        if n and n > room * 1.15 + 1:
            long.append(f"shot {i}: {n} words in {float(sh.get('len') or 0):g}s (room for about {int(room)})")
    return [_r(not long, "Every line fits its shot when spoken", "brief: shot for shot",
               f"At {pace} words a second ({src}), too long to say in the shot: " + "; ".join(long) + ". Cut words, or move a line to the next shot.", block=False)]


def check_run(run_folder, stage: str = "all") -> tuple:
    """Returns (markdown report, number of blocking failures). Writes RUN/research/skill-rules.md."""
    folder = Path(run_folder)
    parts, blocking = [], 0
    if stage in ("all", "concepts"):
        cf = folder / "concepts.json"
        if cf.exists():
            res = check_concepts(json.loads(cf.read_text(encoding="utf-8")))
            parts.append(report("Concepts (meta-ad-concepts)", res))
            blocking += len(summarize(res)["blocking"])
        elif stage == "concepts":
            parts.append("concepts.json is missing.\n")
            blocking += 1
    if stage in ("all", "copy"):
        scripts = sorted((folder / "scripts").glob("*.md"))
        if not scripts and stage == "copy":
            parts.append("No scripts in scripts/.\n")
            blocking += 1
        corpus = research_text(folder)
        for sf in scripts:
            res = check_script(sf.read_text(encoding="utf-8"), maker_of(folder)) + check_sources(sf.read_text(encoding="utf-8"), corpus)
            parts.append(report(f"Script {sf.stem} (meta-ad-copy)", res))
            blocking += len(summarize(res)["blocking"])
    from .production import name_tool, tool_of
    text = name_tool("# Skill rules check\n\n" + "\n".join(parts), tool_of(folder))
    (folder / "research").mkdir(exist_ok=True)
    (folder / "research" / "skill-rules.md").write_text(text, encoding="utf-8")
    return text, blocking
