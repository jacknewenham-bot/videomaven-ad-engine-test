"""What the watched videos taught us, gathered in one place.

    ./wma findings RUN

Reads every RUN/research/watch/*/findings.json (written while watching), and
writes RUN/research/findings.md plus RUN/visuals/findings.html:
- every video with its hook, beats, strongest beat, what to copy
- patterns across them: which hook types keep showing up, how long the hook runs,
  the common beat order, how fast the cuts are
- the buyer words heard, with where

The reference board and the brief read from this. If a watched video has no
findings yet, it's listed as "watched, no findings", and the checkpoint 2 and
reference-board steps won't close until every video on the board has them.
"""

import json
from collections import Counter
from pathlib import Path

from . import media, theme
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e
REQUIRED = ("hook_type", "hook_why", "beats", "strongest_beat", "copy")


def load(run_folder) -> list:
    folder = Path(run_folder) / "research" / "watch"
    out = []
    if not folder.exists():
        return out
    for d in sorted(p for p in folder.iterdir() if p.is_dir()):
        cuts = d / "cuts.json"
        fj = d / "findings.json"
        info = json.loads(cuts.read_text(encoding="utf-8")) if cuts.exists() else {}
        if info.get("ours"):
            continue  # our own cut or footage: compared at checkpoint 5, not a reference
        f = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
        missing = [k for k in REQUIRED if not f.get(k)] if f else list(REQUIRED)
        out.append({"id": d.name, "info": info, "findings": f, "complete": not missing, "missing": missing})
    return out


HOOK_TYPES = ("question", "callout", "number", "mistake", "object to lens", "price shock", "demo", "before-after", "story", "statement")
BEATS = ("hook", "problem", "agitate", "proof", "demo", "story", "objection", "offer", "cta")


def _term(text, vocab) -> str:
    """A free-text label mapped to the fixed list ('proof: the date is checkable' -> 'proof'), or '' when it isn't one."""
    t = str(text or "").strip().lower()
    head = t.split(":")[0].strip()
    for v in vocab:
        if head == v or head.startswith(v + " ") or head.replace("-", " ") == v.replace("-", " "):
            return v
    if head in ("call to action", "call-to-action"):
        return "cta" if "cta" in vocab else ""
    return ""


def _repeated(counter: Counter) -> list:
    """A pattern is something two or more videos share."""
    return [(k, n) for k, n in counter.most_common() if k and n >= 2]


def patterns(items: list) -> dict:
    done = [i["findings"] for i in items if i["complete"]]
    hooks = Counter(_term(f.get("hook_type"), HOOK_TYPES) for f in done if f.get("hook_type"))
    hook_len = [float(b.get("len") or 0) for f in done for b in f.get("beats", []) if str(b.get("beat", "")).lower() == "hook" and b.get("len")]
    orders = Counter(" > ".join(_term(b.get("beat"), BEATS) or "other" for b in f.get("beats", [])) for f in done if f.get("beats"))
    cuts = [i["info"].get("cuts_per_10s") for i in items if i["complete"] and i["info"].get("cuts_per_10s") is not None]
    lengths = [i["info"].get("seconds") for i in items if i["complete"] and i["info"].get("seconds")]
    strongest = Counter(_term(f.get("strongest_beat"), BEATS) for f in done if f.get("strongest_beat"))
    copy = Counter(c.strip().lower() for f in done for c in f.get("copy", []) if c.strip())
    words = [(w, f.get("video", "")) for f in done for w in f.get("buyer_words", []) if w]
    weakest = Counter(_term(f.get("weakest_beat"), BEATS) for f in done if f.get("weakest_beat"))
    return {"videos": len(items), "with_findings": len(done), "hook_types": _repeated(hooks), "hook_seconds": round(sum(hook_len) / len(hook_len), 1) if hook_len else None,
            "beat_orders": _repeated(orders)[:3], "cuts_per_10s": round(sum(cuts) / len(cuts), 1) if cuts else None,
            "seconds": round(sum(lengths) / len(lengths), 1) if lengths else None, "strongest_beats": _repeated(strongest),
            "weakest_beats": _repeated(weakest), "copy": _repeated(copy)[:8], "buyer_words": words}


def markdown(items: list, pat: dict) -> str:
    lines = ["# What the videos taught us", ""]
    if not items:
        return "\n".join(lines + ["No videos watched yet. Watch them with `./wma watch`, fill each findings.json, then run this again.", ""])
    lines += [f"{pat['with_findings']} of {pat['videos']} watched videos have findings.", "", "## Patterns across them", ""]
    if pat["hook_types"]:
        lines.append("- **Hook types that keep showing up:** " + ", ".join(f"{h} ({n})" for h, n in pat["hook_types"]))
    if pat["hook_seconds"] is not None:
        lines.append(f"- **Hook length:** about {pat['hook_seconds']} seconds")
    if pat["beat_orders"]:
        lines.append("- **Most common beat order:** " + "; ".join(f"{o} ({n})" for o, n in pat["beat_orders"]))
    if pat["strongest_beats"]:
        lines.append("- **Strongest beat, most often:** " + ", ".join(f"{b} ({n})" for b, n in pat["strongest_beats"]))
    if pat["cuts_per_10s"] is not None:
        lines.append(f"- **Pacing:** about {pat['cuts_per_10s']} cuts per 10 seconds, videos about {pat['seconds']} seconds long")
    if pat["copy"]:
        lines.append("- **What to copy, by how often it came up:** " + "; ".join(f"{c} ({n})" for c, n in pat["copy"]))
    lines += ["", "## Each video", ""]
    for i in items:
        f, info = i["findings"], i["info"]
        lines.append(f"### {i['id']}" + (f" · {info.get('seconds')}s, {info.get('shots', '?')} shots" if info else ""))
        if not i["complete"]:
            lines += ["Watched, no findings yet. Missing: " + ", ".join(i["missing"]), ""]
            continue
        lines += [f"- Picked because: {f.get('picked_because', '')}", f"- Hook: {f.get('hook_type', '')}. {f.get('hook_why', '')}"]
        beats = f.get("beats", [])
        if beats:
            lines.append("- Beats: " + "; ".join(f"{b.get('beat')} {b.get('at', '')}s+{b.get('len', '')}s{(' (' + b['note'] + ')') if b.get('note') else ''}" for b in beats))
        lines += [f"- Strongest: {f.get('strongest_beat', '')}", f"- Weakest: {f.get('weakest_beat', '')}",
                  "- Copy: " + "; ".join(f.get("copy", [])), "- Don't copy: " + "; ".join(f.get("dont_copy", []))]
        if f.get("buyer_words"):
            lines.append("- Buyer words: " + "; ".join(f'"{w}"' for w in f["buyer_words"]))
        lines.append("")
    if pat["buyer_words"]:
        lines += ["## Buyer words heard in the videos", ""] + [f'- "{w}" ({v})' for w, v in pat["buyer_words"]] + [""]
    return "\n".join(lines)


def page(items: list, pat: dict, brand: str, progress, demo: bool, folder=None) -> str:
    folder = Path(folder) if folder else Path('.')
    stats = "".join(f"<div class='card stat'><b>{_e(v)}</b><span>{_e(k)}</span></div>" for k, v in [
        ("videos watched", pat["videos"]), ("with findings", pat["with_findings"]),
        ("hook length", f"{pat['hook_seconds']}s" if pat["hook_seconds"] is not None else "n/a"),
        ("cuts per 10s", pat["cuts_per_10s"] if pat["cuts_per_10s"] is not None else "n/a")])
    top = max([n for _, n in pat["hook_types"]] or [1])
    bars = "".join(f"<div class='row{' h' if k == 0 else ''}'><span>{_e(h)}</span><i><b style='--w:{round(100 * n / top)}%'></b></i><em>{n}</em></div>" for k, (h, n) in enumerate(pat["hook_types"]))
    orders = "".join(f"<li><b>{_e(o)}</b> <span class='muted'>in {n} video{'s' if n != 1 else ''}</span></li>" for o, n in pat["beat_orders"])
    copy = "".join(f"<li>{_e(c)} <span class='muted'>({n})</span></li>" for c, n in pat["copy"])
    cards = []
    for i in items:
        f, info = i["findings"], i["info"]
        if not i["complete"]:
            cards.append(f"<div class='card'>{media.player(folder, i['id'], 'visuals')}<span class='label'>{_e(i['id'])}</span><p class='muted' style='margin:6px 0 0'>Watched, no findings yet. Missing: {_e(', '.join(i['missing']))}</p></div>")
            continue
        beats = "".join(f"<span class='beat'><b>{_e(b.get('beat'))}</b> {_e(b.get('at', ''))}s</span>" for b in f.get("beats", []))
        cards.append(f"<div class='card'>{media.player(folder, i['id'], 'visuals', caption=f.get('video') or i['id'], link=f.get('source', ''))}<span class='label'>{_e(i['id'])} · {_e(info.get('seconds', ''))}s · {_e(info.get('shots', ''))} shots</span>"
                     f"<h3 style='margin:6px 0 4px'>Hook: {_e(f.get('hook_type', ''))}</h3><p>{_e(f.get('hook_why', ''))}</p>"
                     f"<div class='beats'>{beats}</div>"
                     f"<p><b>Strongest:</b> {_e(f.get('strongest_beat', ''))}<br><b>Weakest:</b> {_e(f.get('weakest_beat', ''))}</p>"
                     f"<p><b>Copy:</b> {_e('; '.join(f.get('copy', [])))}</p>"
                     + (f"<p class='muted'>Buyer words: {_e('; '.join(chr(34) + w + chr(34) for w in f.get('buyer_words', [])))}</p>" if f.get("buyer_words") else "")
                     + f"<p class='muted' style='margin:0;font-size:14px'>Picked because: {_e(f.get('picked_because', ''))}</p></div>")
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Findings</span><span class="pill">{pat['videos']} videos watched</span></div>
  <h1 data-enter="2">What the videos taught us</h1>
  <p class="lead" data-enter="3">Every video was watched frame by frame. This is what worked in each one, and the patterns across them. The reference board and the brief are built from this.</p>
</div></section>
<div class="wrap">
<section><div class="section-head"><h2>By the numbers</h2></div><div class="grid c4">{stats}</div></section>
<section><div class="section-head"><h2>Hook types that keep showing up</h2></div><div class="bars">{bars or "<p class='muted'>No findings yet.</p>"}</div></section>
<section><div class="grid c2"><div><h2>Most common beat order</h2><ul>{orders or '<li class=muted>No findings yet.</li>'}</ul></div><div><h2>What to copy</h2><ul>{copy or '<li class=muted>No findings yet.</li>'}</ul></div></div></section>
<section><div class="section-head"><h2>Each video</h2><p class="muted">Press play. Every one was watched frame by frame; the frames sit next to each player's findings.</p></div><div class="grid c2">{''.join(cards)}</div></section>
<section><div class="card tint next-up"><div><span class="label">All the videos</span><p class="lead" style="margin:4px 0 0">Every video this run found and watched, grouped by where it came from, is on one page.</p></div><div><a class="btn" href="videos.html">Open the video gallery</a></div></div></section>
<section><div class="card tint next-up"><div><span class="label">Feeds into</span><p class="lead" style="margin:4px 0 0">The reference board (one video to copy, chosen from these) and the script's hook and beat order.</p></div><div><a class="btn" href="../journey.html">Back to the journey</a></div></div></section>
</div>"""
    extra = media.CSS + ".beats{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.beat{border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:13px}.beat b{text-transform:capitalize}"
    return theme.page("What the videos taught us", body, brand=brand, crumb="Findings", progress=progress, extra_css=extra, script=theme.BARS_SCRIPT, home="../journey.html", demo=demo)


def build(run_folder) -> dict:
    folder = Path(run_folder)
    run = Run(folder)
    items = load(folder)
    pat = patterns(items)
    (folder / "research").mkdir(exist_ok=True)
    (folder / "research" / "findings.md").write_text(markdown(items, pat), encoding="utf-8")
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))
    (folder / "visuals").mkdir(exist_ok=True)
    theme.write(folder / "visuals" / "findings.html", page(items, pat, run._load().get("brand", ""), progress, run.is_demo(), folder), encoding="utf-8")
    from . import gallery
    gallery.build(folder)
    return {"md": folder / "research" / "findings.md", "html": folder / "visuals" / "findings.html", "videos": pat["videos"], "with_findings": pat["with_findings"],
            "incomplete": [i["id"] for i in items if not i["complete"]]}
