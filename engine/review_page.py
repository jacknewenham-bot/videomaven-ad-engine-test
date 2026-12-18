"""The decision page for a checkpoint: what to weigh, what we recommend, what to pick.

The step before each checkpoint writes RUN/proposals/<cp>.json. This turns it into one
page the reviewer can read in two minutes and decide on: clickable options, the
recommendation pre-selected, considerations up top, evidence one click away, and a
decision bar that writes the exact reply to paste in the chat (or the command to run).

Proposal format:
{
  "checkpoint": "cp3",
  "question": "Which one concept should VideoClaw make first?",
  "decider": "reviewer and founder",          optional, defaults to the stage owner
  "time": "20 minutes",                          optional
  "path": [{"step": "Angles ranked", "detail": "42 angles"}, ...],
  "considerations": [{"title": "Closest to buying", "detail": "..."}],   optional, 2 to 4
  "recommendation": "C1. Strongest buyer evidence and proof we can show.",  optional; else built from recommended options
  "columns": ["avatar", "desire", "awareness", "format", "proof"],
  "pick": {"min": 1, "max": 1},
  "options": [
    {"id": "C1", "title": "...", "score": 71.2, "recommended": true,
     "why": "...", "risks": "...", "fields": {"avatar": "..."}, "evidence": ["..."], "sources": ["https://..."]}
  ],
  "notes": ["anything the reviewer should know"]
}

Optional "groups" split the options into sections, each with its own pick rule
(each option names its group; picks stay one flat list of ids):
  "groups": [{"id": "primary", "label": "...", "min": 1, "max": 1, "columns": [...], "note": "..."}]
"""

import json
from pathlib import Path

from . import theme
from .stages import BY_ID

_e = theme.e


def _rule(mn, mx) -> str:
    if mx == 1 and mn == 1:
        return "Pick one"
    if mx == 1:
        return "Optional. Pick one at most"
    if mx is None:
        return f"Pick at least {mn}" if mn else "Optional"
    if mn == mx:
        return f"Pick {mn}"
    return f"Pick {mn} to {mx}"


def _links(sources) -> str:
    out = []
    for i, src in enumerate(sources or [], start=1):
        src = str(src)
        if src.startswith(("http://", "https://")):
            out.append(f"<a href='{_e(src)}' target='_blank' rel='noopener'>Original video {i}</a>")
    return "<div class='links'>" + " ".join(out) + "</div>" if out else ""


def _option(o: dict, columns: list, group: str, single: bool, top: float) -> str:
    fields = o.get("fields", {})
    rows = "".join(f"<dt>{_e(c.replace('_', ' '))}</dt><dd>{_e(fields.get(c, ''))}</dd>" for c in columns if fields.get(c))
    score = ""
    sc = o.get("score")
    if sc not in (None, "", 0):
        pct = max(3, round(100 * float(sc) / top)) if top else 0
        score = f"<div class='score'><span>Score</span><i><b style='width:{pct}%'></b></i><em>{_e(sc)}</em></div>"
    if o.get("shots"):
        secs = round(sum(float(x.get("len") or 0) for x in o["shots"]), 1)
        rows = f"<dt>Shots</dt><dd>{len(o['shots'])} shots, {secs} seconds</dd>" + rows
    evidence = "".join(f"<li>{_e(x)}</li>" for x in o.get("evidence", []))
    details = f"<details><summary>Evidence</summary><ul>{evidence}</ul></details>" if evidence else ""
    risk = f"<div class='risk'>Risk: {_e(o.get('risks'))}</div>" if o.get("risks") else ""
    rec = "<span class='rec-tag'>Recommended</span>" if o.get("recommended") else ""
    checked = " checked" if o.get("recommended") else ""
    return (f"<label class='opt{' rec' if o.get('recommended') else ''}{' radio' if single else ''}'>"
            f"<input type='checkbox' name='pick' value='{_e(o.get('id'))}' data-group='{_e(group)}' data-single='{1 if single else 0}'{checked}>"
            f"<span class='box' aria-hidden='true'></span>"
            f"<span class='id'>{_e(o.get('id'))}</span>{rec}<span class='title'>{_e(o.get('title'))}</span>"
            f"{o.get('_player', '')}"
            f"<p class='why'>{_e(o.get('why'))}</p>{score}<dl>{rows}</dl>{_links(o.get('sources'))}{risk}{details}</label>")


def _group_block(label: str, rule: str, note: str, options: list, columns: list, group: str, single: bool) -> str:
    top = max([float(o.get("score") or 0) for o in options] or [0])
    cards = "".join(_option(o, columns, group, single, top) for o in options)
    note_html = f"<p class='muted measure'>{_e(note)}</p>" if note else ""
    return (f"<div class='section-head'><h2>{_e(label)}</h2><span class='pill'>{_e(rule)}</span></div>{note_html}"
            f"<div class='options' role='group' aria-label='{_e(label)}'>{cards}</div>")


def render(proposal: dict, brand: str = "", progress: tuple = None, demo: bool = False) -> str:
    cp = proposal.get("checkpoint", "")
    stage = BY_ID.get(cp)
    name = stage.name if stage else cp
    decider = proposal.get("decider") or (stage.owner if stage else "you")
    options = proposal.get("options", [])
    columns = proposal.get("columns", [])
    pick = proposal.get("pick", {})
    groups = proposal.get("groups") or []
    recommended = [o for o in options if o.get("recommended")]

    kicker = (f"<div class='kicker'><span class='pill you'>Your decision</span><span class='pill'>{_e(decider)}</span>"
              + (f"<span class='pill'>{_e(proposal['time'])}</span>" if proposal.get("time") else "")
              + f"<span class='pill'>{len(options)} options</span></div>")
    path = ""
    if proposal.get("path"):
        nodes = [f"<div class='node'><b>{_e(p.get('step'))}</b><span>{_e(p.get('detail'))}</span></div>" for p in proposal["path"]]
        path = ("<section><div class='section-head'><h2>How we got here</h2></div><div class='path'>"
                + "<span class='arrow'>&rarr;</span>".join(nodes)
                + f"<span class='arrow'>&rarr;</span><div class='node here'><b>{_e(name)}</b><span>now</span></div></div></section>")
    consider = ""
    if proposal.get("considerations"):
        cards = "".join(f"<div class='card'><h3>{_e(c.get('title'))}</h3><p class='muted' style='margin:0'>{_e(c.get('detail'))}</p></div>"
                        for c in proposal["considerations"])
        consider = f"<section><div class='section-head'><h2>What to weigh</h2></div><div class='grid c3 consider'>{cards}</div></section>"
    rec_text = proposal.get("recommendation")
    if not rec_text and recommended:
        rec_text = "; ".join(f"{o.get('id')}, {o.get('title')}. {o.get('why', '')}".strip() for o in recommended)
    rec = ""
    if rec_text:
        rec = (f"<section><div class='card inv'><span class='label'>Our recommendation</span>"
               f"<p class='lead' style='margin:6px 0 0'>{_e(rec_text)}</p>"
               f"<p class='muted' style='margin:10px 0 0;font-size:14px'>Already selected below. Change anything you disagree with, then decide.</p></div></section>")

    if groups:
        blocks = []
        for g in groups:
            opts = [o for o in options if o.get("group") == g.get("id")]
            if opts:
                blocks.append(_group_block(g.get("label", g.get("id")), _rule(g.get("min", 0), g.get("max")), g.get("note", ""),
                                           opts, g.get("columns", columns), g.get("id"), g.get("max") == 1))
        options_html = "<section>" + "</section><section>".join(blocks) + "</section>"
    else:
        single = pick.get("max") == 1
        options_html = "<section>" + _group_block("The options", _rule(pick.get("min", 0), pick.get("max")), "", options, columns, "all", single) + "</section>"

    notes = ""
    if proposal.get("notes"):
        notes = "<section><div class='section-head'><h2>Worth knowing</h2></div><ul class='measure'>" + "".join(
            f"<li>{_e(n)}</li>" for n in proposal["notes"]) + "</ul></section>"

    rules = {"groups": [{"id": g.get("id"), "label": g.get("label", g.get("id")), "min": g.get("min", 0), "max": g.get("max")} for g in groups]
             if groups else [{"id": "all", "label": "Options", "min": pick.get("min", 0), "max": pick.get("max", len(options))}],
             "checkpoint": cp, "total_max": proposal.get("total_max")}

    body = f"""
<section class="hero">
  <div class="wrap">
    <div data-enter="1">{kicker}</div>
    <h1 data-enter="2" class="measure">{_e(proposal.get('question', name))}</h1>
    <p data-enter="3" class="lead muted">{_e(name)}. Read what to weigh and the recommendation, click the options you want, add a one-line reason, and approve.</p>
  </div>
</section>
<div class="wrap">{path}{consider}{rec}{options_html}{notes}</div>
<div class="decide" id="decide"><div class="wrap">
  <div class="picked" id="picked" aria-live="polite"></div>
  <div class="btn-row"><button class="btn primary" id="approve">Approve these picks</button><button class="btn" id="reject">Send back</button></div>
  <div class="fields"><input id="reviewer" placeholder="Your name" aria-label="Your name"><textarea id="notes" placeholder="One line: why this pick (the next run learns from it)" aria-label="Reason"></textarea></div>
  <div class="err" id="err"></div>
  <div class="result" id="out"><span class="label">Paste this in the chat</span><pre id="chatline"></pre>
    <div class="btn-row"><button class="btn primary" id="copychat">Copy reply</button><button class="btn" id="copycmd">Copy command</button><button class="btn quiet" id="save">Download decision file</button></div></div>
</div></div>"""

    script = """
const R=%s;const picked=document.getElementById('picked'),err=document.getElementById('err'),out=document.getElementById('out');
const chip=(g)=>[...document.querySelectorAll('input[name=pick][data-group="'+g+'"]:checked')].map(i=>i.value);
function refresh(){const all=[...document.querySelectorAll('input[name=pick]:checked')].map(i=>i.value);
  picked.innerHTML=all.length?('Selected: <b>'+all.join(', ')+'</b>'):'Nothing selected yet.';err.textContent='';}
document.querySelectorAll('input[name=pick]').forEach(i=>i.addEventListener('change',()=>{
  if(i.checked&&i.dataset.single==='1'){document.querySelectorAll('input[name=pick][data-group="'+i.dataset.group+'"]').forEach(o=>{if(o!==i)o.checked=false;});}
  refresh();}));
function decision(approve){const picks=[...document.querySelectorAll('input[name=pick]:checked')].map(i=>i.value);
  const reviewer=document.getElementById('reviewer').value.trim(),notes=document.getElementById('notes').value.trim();
  if(!notes){err.textContent='Add a one-line reason. The next run learns from it.';document.getElementById('notes').focus();return null;}
  if(approve){for(const g of R.groups){const n=chip(g.id).length,mn=g.min||0,mx=g.max==null?99:g.max;
    if(n<mn||n>mx){err.textContent=g.label+': '+(mn===mx?'pick '+mn:'pick '+mn+' to '+mx)+'.';return null;}}
    if(R.total_max&&picks.length>R.total_max){err.textContent='Pick at most '+R.total_max+' in total, so the video stays close to its source.';return null;}}
  return {checkpoint:R.checkpoint,approve,picks,reviewer:reviewer||'unnamed',notes};}
let D=null;
function show(d){D=d;const verb=d.approve?'Approve':'Send back';
  const line=verb+' '+d.checkpoint+(d.picks.length?': '+d.picks.join(', '):'')+'. Reason: '+d.notes+(d.reviewer!=='unnamed'?' ('+d.reviewer+')':'');
  document.getElementById('chatline').textContent=line;out.classList.add('show');out.scrollIntoView({behavior:'smooth',block:'nearest'});}
async function record(d){if(!window.__ENGINE_API){show(d);return;}
  err.textContent='Recording…';
  try{const r=await fetch('/api/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});const j=await r.json();
    if(!r.ok){err.textContent=j.error||'Could not record.';return;}
    document.querySelector('.decide .btn-row').innerHTML='<span class="pill teal">Recorded</span>';
    out.innerHTML='<span class="label">Done</span><p class="lead" style="margin:6px 0 0">'+(d.approve?'Approved':'Sent back')+(d.picks.length?': '+d.picks.join(', '):'')+'.</p><p class="muted" style="margin:6px 0 0">'+(j.next?'Next: '+j.next+'. '+(j.next_you?'You: '+j.next_you:'Claude handles it; tell it "next" in the chat.'):'Run complete.')+'</p><div class="btn-row" style="margin-top:12px"><a class="btn primary" href="../journey.html">Back to the journey</a></div>';
    out.classList.add('show');out.scrollIntoView({behavior:'smooth',block:'nearest'});}
  catch(e){show(d);}}
document.getElementById('approve').onclick=()=>{const d=decision(true);if(d)record(d);};
document.getElementById('reject').onclick=()=>{const d=decision(false);if(d)record(d);};
async function copy(t,msg){try{await navigator.clipboard.writeText(t);err.textContent=msg;}catch(e){err.textContent='Select the text and copy it.';}}
document.getElementById('copychat').onclick=()=>copy(document.getElementById('chatline').textContent,'Copied. Paste it in the chat with Claude.');
document.getElementById('copycmd').onclick=()=>{if(!D)return;copy('python -m engine decide RUN '+D.checkpoint+(D.approve?' --approve':' --reject')+(D.picks.length?' --picks '+D.picks.join(','):'')+' --reviewer "'+D.reviewer+'" --notes "'+D.notes.replace(/"/g,"'")+'"','Copied. Replace RUN with the run folder.');};
document.getElementById('save').onclick=()=>{if(!D)return;const a=document.createElement('a');a.href='data:application/json,'+encodeURIComponent(JSON.stringify(D,null,2));a.download=D.checkpoint+'-decision.json';a.click();};
refresh();
""" % json.dumps(rules)
    from . import media
    return theme.page(f"{name}: decide", body, brand=brand, crumb=f"{_e(stage.phase) if stage else ''} · {_e(name)}", progress=progress, script=script, home="../journey.html", demo=demo,
                      extra_css=media.CSS + ".opt .player{margin:10px 0}.opt .player video{max-height:300px}"
                      ".scorechip{margin:8px 0;display:flex;flex-direction:column;gap:2px;font-size:13px}.scorechip a{font-weight:600;color:var(--ink);text-decoration:none}"
                      ".scorechip b{font-size:20px}.scorechip span{color:var(--muted)}"
                      ".why-angle{margin:10px 0;padding:10px 12px;border-radius:12px;background:#fff;border:1px solid var(--line);font-size:13px;text-align:left}")


def _concepts_of(folder: Path) -> list:
    p = folder / "concepts.json"
    if not p.exists():
        return []
    c = json.loads(p.read_text(encoding="utf-8"))
    return c.get("concepts", c) if isinstance(c, dict) else c


def build(run_folder, checkpoint_id: str) -> Path:
    from .run import APPROVED, DONE, SKIPPED, Run
    folder = Path(run_folder)
    proposal = json.loads((folder / "proposals" / f"{checkpoint_id}.json").read_text(encoding="utf-8"))
    run = Run(folder)
    statuses = [st for _, st in run.status()]
    progress = (sum(1 for st in statuses if st in (DONE, APPROVED)), sum(1 for st in statuses if st != SKIPPED))
    out_dir = folder / "reviews"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{checkpoint_id}.html"
    from . import media
    cards = {}
    if checkpoint_id == "cp3" and (folder / "concepts.json").exists():
        from . import scorecard
        try:
            cards = {c["id"]: c for c in scorecard.evaluate(folder)}
        except Exception:
            cards = {}
    for o in proposal.get("options", []):
        o["_player"] = media.players_for_sources(folder, o.get("sources"), "reviews", str(o.get("watch", "")))
        if checkpoint_id == "cp3":
            from . import matrix as mx
            concept = next((x for x in _concepts_of(folder) if x.get("id") == o.get("id")), None)
            o["_player"] = mx.why_html(folder, concept, "../") + o["_player"]
        c = cards.get(o.get("id"))
        if c:
            o.pop("score", None)  # the scorecard total replaces any older score, so the page shows one number per concept
            weak = min(c["rows"].items(), key=lambda kv: kv[1][0])
            o["_player"] = (f"<p class='scorechip'><a href='../visuals/scorecard.html'><b>{c['total']}</b>/100 · {theme.e(c['verdict'])}</a>"
                            f"<span>Weakest: {theme.e(weak[0])} ({theme.e(weak[1][1])})</span></p>") + o["_player"]
    out.write_text(render(proposal, run._load().get("brand", ""), progress, run.is_demo()), encoding="utf-8")
    return out
