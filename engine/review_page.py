"""Build a visual decision page for a checkpoint.

The step before each checkpoint writes a proposal file (proposals/cpN.json).
This module turns it into one self-contained HTML page the reviewer opens in a
browser. The page shows how the system got here, a score chart, and a table of
options with the system's recommendations marked. The reviewer ticks choices,
writes a reason, and copies or downloads a decision file to record with:

    python -m engine decide RUN_FOLDER cp3 decision.json

Proposal format:
{
  "checkpoint": "cp3",
  "question": "Which concepts should we test first?",
  "path": [{"step": "Angles ranked", "detail": "42 angles"}, ...],
  "columns": ["avatar", "desire", "awareness", "format", "proof"],
  "pick": {"min": 2, "max": 3},
  "options": [
    {"id": "C1", "title": "...", "score": 71.2, "recommended": true,
     "why": "...", "risks": "...", "fields": {"avatar": "..."}, "evidence": ["..."]}
  ],
  "notes": ["anything the reviewer should know"]
}
"""

import html
import json
from pathlib import Path

from .stages import BY_ID


def _e(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0d1416);--ink:light-dark(#14161a,#e8eef0);--mute:light-dark(#5b6168,#9aa6ab);--rule:light-dark(#d9dde0,#26343a);--teal:light-dark(#0b5d63,#5fb8bf);--tint:light-dark(#e6f1f1,#132a2d)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 16px 64px}
h1{font:400 clamp(26px,4vw,40px)/1.1 Georgia,serif;margin:0 0 6px}
h2{font:400 22px/1.2 Georgia,serif;margin:36px 0 12px}
.mute{color:var(--mute)}
.path{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.path div{border:1px solid var(--rule);border-radius:10px;padding:8px 12px;font-size:14px}
.path div b{display:block;font-weight:600}
.path i{color:var(--mute);font-style:normal}
.bars div{display:grid;grid-template-columns:minmax(0,14em) minmax(0,1fr) 4em;gap:10px;align-items:center;font-size:14px;margin:6px 0}
.bars span.b{height:14px;background:var(--rule);border-radius:4px;display:block}
.bars span.b.r{background:var(--teal)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:10px 8px;border-bottom:1px solid var(--rule)}
th{font-weight:600}
tr.rec{background:var(--tint)}
.tag{display:inline-block;font-size:12px;font-weight:600;padding:1px 8px;border-radius:999px;background:var(--teal);color:var(--bg)}
ul{margin:4px 0;padding-left:18px}
label{cursor:pointer}
input[type=checkbox]{width:20px;height:20px}
textarea,input[type=text]{width:100%;font:16px/1.5 inherit;padding:10px;border:1px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink)}
button{font:600 15px/1 inherit;padding:12px 16px;border-radius:8px;border:1px solid var(--teal);background:var(--teal);color:var(--bg);cursor:pointer;min-height:44px}
button.alt{background:transparent;color:var(--teal)}
.row{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
pre{white-space:pre-wrap;background:var(--tint);padding:12px;border-radius:8px;font-size:13px}
.err{color:#b3261e;font-size:14px;min-height:1.4em}
"""

SCRIPT = """
{
const P=JSON.parse(document.getElementById('proposal').textContent);
const out=document.getElementById('out'),err=document.getElementById('err');
function build(approve){
  const picks=[...document.querySelectorAll('input[name=pick]:checked')].map(i=>i.value);
  const notes=document.getElementById('notes').value.trim();
  const who=document.getElementById('who').value.trim();
  const mn=(P.pick&&P.pick.min)||0,mx=(P.pick&&P.pick.max)||P.options.length;
  if(!who){err.textContent='Add your name.';return null;}
  if(!notes){err.textContent='Add a one-line reason. The next run learns from it.';return null;}
  if(approve&&(picks.length<mn||picks.length>mx)){err.textContent='Pick between '+mn+' and '+mx+' options.';return null;}
  err.textContent='';
  return {checkpoint:P.checkpoint,reviewer:who,approve:approve,picks:picks,notes:notes};
}
function show(d){out.textContent=JSON.stringify(d,null,2);}
document.getElementById('approve').addEventListener('click',()=>{const d=build(true);if(d)show(d);});
document.getElementById('reject').addEventListener('click',()=>{const d=build(false);if(d)show(d);});
document.getElementById('copy').addEventListener('click',async()=>{
  if(!out.textContent){err.textContent='Approve or send back first.';return;}
  try{await navigator.clipboard.writeText(out.textContent);err.textContent='Copied. Save it as decision.json.';}
  catch(e){err.textContent='Copy blocked here. Select the text below and copy it.';}
});
document.getElementById('save').addEventListener('click',()=>{
  if(!out.textContent){err.textContent='Approve or send back first.';return;}
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([out.textContent],{type:'application/json'}));
  a.download=P.checkpoint+'-decision.json';a.click();
});
}
"""


def render(proposal: dict) -> str:
    cp = proposal.get("checkpoint", "")
    stage = BY_ID.get(cp)
    title = stage.name if stage else cp
    owner = stage.owner if stage else ""
    options = proposal.get("options", [])
    columns = proposal.get("columns", [])
    pick = proposal.get("pick", {})
    top = max([float(o.get("score") or 0) for o in options] or [1]) or 1

    path_html = " <i>&rarr;</i> ".join(
        f"<div><b>{_e(p.get('step'))}</b><span class='mute'>{_e(p.get('detail'))}</span></div>"
        for p in proposal.get("path", [])
    )
    bars = "".join(
        f"<div><span>{_e(o.get('id'))} · {_e(o.get('title'))}</span>"
        f"<span class='b{' r' if o.get('recommended') else ''}' style='width:{max(2, round(100 * float(o.get('score') or 0) / top))}%'></span>"
        f"<span>{_e(o.get('score'))}</span></div>"
        for o in options
    )
    head = "".join(f"<th>{_e(c)}</th>" for c in columns)
    rows = []
    for o in options:
        fields = o.get("fields", {})
        cells = "".join(f"<td>{_e(fields.get(c, ''))}</td>" for c in columns)
        evidence = "".join(f"<li>{_e(x)}</li>" for x in o.get("evidence", []))
        rec = "<span class='tag'>Recommended</span><br>" if o.get("recommended") else ""
        checked = " checked" if o.get("recommended") else ""
        rows.append(
            f"<tr class='{'rec' if o.get('recommended') else ''}'>"
            f"<td><label><input type='checkbox' name='pick' value='{_e(o.get('id'))}'{checked}> {_e(o.get('id'))}</label></td>"
            f"<td>{rec}<b>{_e(o.get('title'))}</b><br><span class='mute'>{_e(o.get('why'))}</span>"
            f"{'<br><span class=mute>Risk: ' + _e(o.get('risks')) + '</span>' if o.get('risks') else ''}</td>"
            f"{cells}<td>{_e(o.get('score'))}</td><td><ul>{evidence}</ul></td></tr>"
        )
    notes = "".join(f"<li>{_e(n)}</li>" for n in proposal.get("notes", []))
    data = json.dumps(proposal).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(title)}</title><style>{CSS}</style></head><body><main>
<p class="mute">Decision for: {_e(owner)}</p>
<h1>{_e(proposal.get('question', title))}</h1>
<p class="mute">{_e(title)}. Recommendations are pre-ticked. Change anything you disagree with.</p>
<h2>How the system got here</h2><div class="path">{path_html}</div>
<h2>Scores</h2><div class="bars">{bars}</div>
<h2>Options</h2><div class="scroll"><table><thead><tr><th>Pick</th><th>Option</th>{head}<th>Score</th><th>Evidence</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
{f'<h2>Worth knowing</h2><ul>{notes}</ul>' if notes else ''}
<h2>Your decision</h2>
<p class="mute">Choose {_e(pick.get('min', 0))} to {_e(pick.get('max', len(options)))}.</p>
<p><input type="text" id="who" placeholder="Your name"></p>
<p><textarea id="notes" rows="3" placeholder="One line on why. The next run learns from this."></textarea></p>
<div class="row"><button id="approve">Approve these picks</button><button id="reject" class="alt">Send back</button><button id="copy" class="alt">Copy decision</button><button id="save" class="alt">Download decision</button></div>
<p class="err" id="err" aria-live="polite"></p><pre id="out"></pre>
</main><script type="application/json" id="proposal">{data}</script><script>{SCRIPT}</script></body></html>"""


def build(run_folder, checkpoint_id: str) -> Path:
    folder = Path(run_folder)
    proposal = json.loads((folder / "proposals" / f"{checkpoint_id}.json").read_text())
    out_dir = folder / "reviews"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{checkpoint_id}.html"
    out.write_text(render(proposal))
    return out
