"""The hand-off page: what to do next once the brief and scripts are approved.

Three paths, each with its exact next step:
1. Make the video: send the brief to VideoClaw (or another tool that takes a shot list).
2. Tweak the script: reopen the copy stage, change a line, rerun the checks.
3. Tweak the plan: reopen a checkpoint and pick differently.
4. Make it pop (optional): recommendations from the research, `./wma pop`.
Built after checkpoint 4 and at export: RUN/handoff.html.
"""

import json
from pathlib import Path

from . import theme
from .run import APPROVED, DONE, SKIPPED, Run

_e = theme.e


def render(folder: Path, run: Run) -> str:
    state = run._load()
    brand = state.get("brand", "")
    maker = run.mode()
    brief = folder / "videoclaw-brief.md"
    brief_text = brief.read_text(encoding="utf-8") if brief.exists() else ""
    scripts = sorted((folder / "scripts").glob("*.md")) if (folder / "scripts").exists() else []
    style = json.loads((folder / "style.json").read_text(encoding="utf-8")) if (folder / "style.json").exists() else {}
    primary = style.get("primary", {})
    cp4 = state["stages"].get("cp4", {})
    concept = (state["stages"].get("cp3", {}).get("picks") or ["the concept"])[0]
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))

    ready = cp4.get("status") == APPROVED and brief.exists()
    st = {s: (state["stages"].get(s) or {}).get("status") for s in ("cp5", "launch", "cp6")}
    finished = run.next_stage() is None
    if finished:
        title = "your WMA run is complete"
        headline = (f"{concept} is made, approved, launched, and checked against your baseline. "
                    + (("The full plan is in plan.md. " if __import__("engine.export", fromlist=["is_current"]).is_current(folder)
                        else "Something changed since plan.md was exported: export again to bring it up to date. ") if (folder / "plan.md").exists() else "")
                    + "To test another angle, tweak the plan below, or start a new run.")
    elif st["cp5"] == APPROVED:
        title = "your WMA video is approved"
        headline = f"The {concept} video passed checkpoint 5. Next, launch one campaign for it, then read the weekly results at checkpoint 6."
    elif ready:
        title = "time to make your WMA video"
        headline = f"{concept} is approved and briefed. Your WMA plan is done. Pick what happens next."
    else:
        title = "your hand-off"
        headline = "The brief isn't approved yet. Finish checkpoint 4 first, then come back here."

    why_section = ""
    try:
        from . import matrix as mx
        cpath = folder / "concepts.json"
        cs = json.loads(cpath.read_text(encoding="utf-8")) if cpath.exists() else []
        cs = cs.get("concepts", cs) if isinstance(cs, dict) else cs
        c = next((x for x in cs if x.get("id") == concept), None)
        why = mx.why_html(folder, c, "")
        mini = mx.mini_html(folder, "")
        if why:
            why_section = (f"<section><div class='wrap'><div class='section-head'><h2>Why this angle</h2><p class='muted'>Where {_e(concept)} sits in the opportunity matrix, and how its score was built.</p></div>"
                           f"{why}{mini}</div></section>")
    except Exception:
        why_section = ""

    if maker == "film":
        make_card = f"""
<div class="card lift" style="display:flex;flex-direction:column;gap:10px">
  <span class="label">Path 1</span><h2 style="margin:0">Film the video</h2>
  <p class="measure" style="margin:0">Film the shots in the brief's remake map, in order, at the source video's timing. Each row says what's on screen, the on-screen text, and the line said.</p>
  <ul style="margin:0;padding-left:18px">
    <li>Source video to copy: <b>{_e(primary.get('title') or 'see the brief')}</b>{(' (' + str(len(primary.get('shots', []))) + ' shots)') if primary.get('shots') else ''}</li>
    <li>Put the takes in <code>footage/</code>. Claude cuts a first draft in 9:16 and 4:5 with captions</li>
    <li>Then checkpoint 5: watch the first cut next to the source</li>
  </ul>
  <div class="btn-row" style="margin-top:auto"><button class="btn primary" id="copybrief">Copy the shot list</button><a class="btn" href="videoclaw-brief.md">Open the brief</a></div>
</div>"""
    else:
        make_card = f"""
<div class="card lift" style="display:flex;flex-direction:column;gap:10px">
  <span class="label">Path 1</span><h2 style="margin:0">Make the video</h2>
  <p class="measure" style="margin:0">Paste the brief into VideoClaw. It has the one source video, the shot-by-shot remake map, the script, and the brand assets. Nothing else is needed.</p>
  <ul style="margin:0;padding-left:18px">
    <li>Source video to copy: <b>{_e(primary.get('title') or 'see the brief')}</b>{(' (' + str(len(primary.get('shots', []))) + ' shots)') if primary.get('shots') else ''}</li>
    <li>Brand assets: <code>assets.md</code> and the files in <code>assets/</code></li>
    <li>When the video comes back, put it in <code>cuts/</code> or upload it in the chat. Then checkpoint 5: watch it next to the source</li>
  </ul>
  <div class="btn-row" style="margin-top:auto"><button class="btn primary" id="copybrief">Copy the brief</button><a class="btn" href="videoclaw-brief.md">Open the brief</a></div>
</div>"""
    script_card = f"""
<div class="card lift" style="display:flex;flex-direction:column;gap:10px">
  <span class="label">Path 2</span><h2 style="margin:0">Tweak the script</h2>
  <p class="measure" style="margin:0">Change a hook, a line, or the call to action. The rules check and the Vale linters run again, and the brief rebuilds so the remake map matches.</p>
  <p style="margin:0"><b>In the chat, say:</b> "Change the hook of {_e(concept)} to …" or "Make line 2 shorter."</p>
  <p class="muted" style="margin:0;font-size:14px">What Claude runs for you: <code>reopen copy</code>, the edit, <code>rules</code>, <code>lint</code>, <code>brief</code>, then checkpoint 4 again.</p>
  <div class="btn-row" style="margin-top:auto">{''.join(f"<a class='btn' href='scripts/{_e(s.name)}'>Open {_e(s.stem)}</a>" for s in scripts) or '<span class="muted">No scripts yet</span>'}</div>
</div>"""
    plan_card = f"""
<div class="card lift" style="display:flex;flex-direction:column;gap:10px">
  <span class="label">Path 3</span><h2 style="margin:0">Tweak the plan</h2>
  <p class="measure" style="margin:0">Pick a different concept, copy a different video, or change the offer. Go back to the checkpoint that owns that choice. Everything after it reruns; everything before it stays.</p>
  <ul style="margin:0;padding-left:18px">
    <li>Different concept: <a href="reviews/cp3.html">checkpoint 3</a></li>
    <li>Different video to copy: <a href="reviews/cp3b.html">checkpoint 3b</a></li>
    <li>Different avatars or offer: <a href="reviews/cp1.html">checkpoint 1</a></li>
  </ul>
  <p style="margin:0"><b>In the chat, say:</b> "Go back to checkpoint 3b, I want S2 instead."</p>
  <div class="btn-row" style="margin-top:auto"><a class="btn" href="journey.html">Open the journey map</a></div>
</div>"""
    pop_exists = (folder / "visuals" / "pop.html").exists()
    pop_card = f"""
<div class="card lift" style="display:flex;flex-direction:column;gap:10px;border-style:dashed">
  <span class="label">Path 4, optional</span><h2 style="margin:0">Make it pop</h2>
  <p class="measure" style="margin:0">Before the video is made, a short list of changes the research argues for: hook length against the references, the beat they won on, buyer words the script skips, a second hook worth a cheap test. Each with its evidence. Nothing is applied until you say so.</p>
  <p style="margin:0"><b>In the chat, say:</b> "Make it pop."</p>
  <p class="muted" style="margin:0;font-size:14px">What Claude runs for you: reads the findings and the brief, writes its own recommendations to <code>pop.json</code>, then <code>./wma pop</code> builds the page.</p>
  <div class="btn-row" style="margin-top:auto">{'<a class="btn primary" href="visuals/pop.html">Open the recommendations</a>' if pop_exists else '<span class="muted">Not built yet. Say "Make it pop" in the chat.</span>'}</div>
</div>"""
    folder_rows = [("videoclaw-brief.md", "The brief: one concept, one video to copy, the remake map, the script"),
                   ("plan.md", "Everything in one document"), ("journey.html", "The map of the run"),
                   ("research/skill-rules.md", "The pass/fail table for the two Meta skills"),
                   ("research/reference-board.md", "The videos considered, with their shots"),
                   ("assets.md", "Brand assets for the video"), ("visuals/pop.html", "Optional: how to make the video land harder, with the evidence")]
    rows = "".join(f"<tr><td><a href='{_e(p)}'>{_e(p)}</a></td><td>{_e(d)}</td></tr>" for p, d in folder_rows if (folder / p).exists())
    body = f"""
<section class="hero"><div class="wrap">
  <div class="kicker" data-enter="1"><span class="pill teal">Hand-off</span><span class="pill">{_e({'videoclaw': 'VideoClaw makes the video', 'film': 'You film the video', 'both': 'VideoClaw and your filming'}[maker])}</span></div>
  <h1 data-enter="2">{_e(brand)}: {_e(title)}</h1>
  <p class="lead" data-enter="3">{_e(headline)}</p>
</div></section>
{why_section}<section><div class="wrap"><div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr))">{make_card}{script_card}{plan_card}{pop_card}</div></div></section>
<section><div class="wrap"><div class="section-head"><h2>What's in the folder</h2></div><div class="scroll"><table><thead><tr><th>File</th><th>What it is</th></tr></thead><tbody>{rows}</tbody></table></div></div></section>
<section><div class="wrap"><div class="card tint next-up"><div><span class="label">After the video</span><p class="lead" style="margin:4px 0 0">Checkpoint 5 compares it with the source. Then launch one campaign for {_e(concept)}, and checkpoint 6 reads the weekly results against your audit baseline.</p></div><div><a class="btn" href="journey.html">Journey map</a></div></div></div></section>
<textarea id="brieftext" hidden>{_e(brief_text)}</textarea>"""
    script = """
document.getElementById('copybrief').onclick=async()=>{const t=document.getElementById('brieftext').value;const b=document.getElementById('copybrief');
 try{await navigator.clipboard.writeText(t);b.textContent=b.textContent.indexOf('shot list')>=0?'Copied: the shot list for filming':'Copied: paste it into VideoClaw';}catch(e){b.textContent='Open the brief and copy it there';}};
"""
    from .matrix import MINI_CSS
    return theme.page(f"{brand}: what to do next", body, brand=brand, crumb="Hand-off", progress=progress, script=script, demo=run.is_demo(),
                      extra_css=MINI_CSS + ":root{--line:rgba(20,21,26,.16)}")


def build(run_folder) -> Path:
    folder = Path(run_folder)
    run = Run(folder)
    out = folder / "handoff.html"
    theme.write(out, render(folder, run), encoding="utf-8")
    return out
