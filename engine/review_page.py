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
  <div class="fields"><input id="reviewer" placeholder="Your name" aria-label="Your name"><textarea id="notes" placeholder="One line: why this pick (it goes in the decision log, which the next run reads at kickoff)" aria-label="Reason"></textarea></div>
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
  if(!notes){err.textContent='Add a one-line reason. It goes in the decision log.';document.getElementById('notes').focus();return null;}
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
document.getElementById('copycmd').onclick=()=>{if(!D)return;copy('./wma decide RUN '+D.checkpoint+(D.approve?' --approve':' --reject')+(D.picks.length?' --picks '+D.picks.join(','):'')+' --reviewer "'+D.reviewer+'" --notes "'+D.notes.replace(/"/g,"'")+'"','Copied. Replace RUN with the run folder.');};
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
    if checkpoint_id == "cp3" and proposal.get("options"):
        theme.write(out, build_cp3(folder, proposal, run._load().get("brand", ""), run.is_demo()), encoding="utf-8")
        return out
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
    theme.write(out, render(proposal, run._load().get("brand", ""), progress, run.is_demo()), encoding="utf-8")
    return out


# The concept pick (checkpoint 3): a ranked list on the left, the selected concept on the right.
FIELD_ORDER = [("avatar", "Avatar"), ("desire", "Desire"), ("awareness", "Awareness"), ("format", "Format"), ("messenger", "Messenger"), ("proof", "Proof")]

CP3_CSS = """
.cplead{display:flex;flex-direction:column;gap:16px}
.cplead h1{margin:0;font-family:var(--display);font-weight:400;font-size:clamp(27px,3.6vw,46px);line-height:1.1;letter-spacing:-.02em;text-transform:uppercase}
.cplead p{margin:0;max-width:38em;font-size:19px;line-height:1.5;text-wrap:pretty}
.cpsplit{margin-top:32px;display:flex;flex-wrap:wrap;align-items:flex-start;gap:32px 40px}
.cplist{flex:1 1 330px;min-width:0;display:flex;flex-direction:column;gap:4px}
.cpbtn{display:flex;align-items:center;gap:18px;width:100%;min-height:84px;box-sizing:border-box;padding:14px 18px;border:0;border-radius:20px;background:transparent;color:var(--ink);font:inherit;text-align:left;cursor:pointer}
.cpbtn:hover{background:rgba(20,21,26,.05)}
.cpbtn[aria-pressed=true]{background:var(--mint)}
.cpbtn .s{flex:none;min-width:40px;font-size:28px;line-height:1;font-weight:600;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.cpbtn .b{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.cpbtn .t{font-size:18px;line-height:1.3;font-weight:600}
.cpbtn .u{font-size:15px;color:var(--muted)}
.cplist .note{margin:10px 18px 0;font-size:15px;color:var(--muted)}
.cpwrap{flex:1.25 1 380px;min-width:0;display:flex;flex-direction:column;gap:16px}
.cpanel{box-sizing:border-box;padding:28px;border-radius:24px;background:var(--mint);display:flex;flex-direction:column;gap:20px}
.js .cpanel[data-off]{display:none}
.cpanel .hd{display:flex;flex-direction:column;gap:8px}
.cpanel .hd>span{font-size:15px}
.cpanel h2{margin:0;font-family:var(--font);font-size:28px;line-height:1.2;font-weight:600;letter-spacing:-.02em;text-transform:none;text-wrap:balance}
.cpanel .hd p{margin:0;font-size:17px}
.approve{align-self:stretch;min-height:56px;border:0;border-radius:999px;background:var(--ink);color:var(--paper);font:inherit;font-size:17px;font-weight:600;cursor:pointer}
.approve:hover{background:#2a2c33}
.done-msg{margin:0;min-height:56px;display:flex;align-items:center;justify-content:center;border-radius:999px;border:2px solid var(--ink);font-size:17px;font-weight:600}
.cpanel .watch{margin:0;font-size:16px}
.cpanel .watch strong{font-weight:600}
.cpanel summary{min-height:52px}
.cpanel .ev{padding-bottom:14px;display:flex;flex-direction:column;gap:8px}
.cpanel .ev p{margin:0;font-size:16px}
.cpanel .ev .player{margin:6px 0}
.cpanel .ev video{max-height:320px;border-radius:14px}
.cpanel .ang{padding-bottom:10px}
.cpanel .ang p{margin:0 0 8px;font-size:16px}
.cpanel .ang a{display:inline-block;margin-top:8px;font-size:16px;text-underline-offset:4px}
.cpanel .err{font-size:15px;font-weight:600;margin:0}
.cpanel textarea{width:100%;box-sizing:border-box;min-height:72px;font:inherit;font-size:16px;border:1px solid rgba(20,21,26,.2);border-radius:14px;padding:10px 12px;background:var(--paper);color:var(--ink)}
.cpanel .why-in{display:flex;flex-direction:column;gap:10px;padding-bottom:12px}
.cpanel .why-in label{font-size:15px;color:var(--muted)}
.cpanel .send{align-self:flex-start;min-height:44px;border:1px solid var(--ink);background:transparent;border-radius:999px;padding:8px 18px;font:inherit;font-size:16px;font-weight:600;cursor:pointer}
.cpanel pre{white-space:pre-wrap;margin:0;font-size:15px;background:var(--paper);border-radius:14px;padding:12px}
"""

CP3_JS = """
(function(){document.documentElement.classList.add('js');
var bs=[].slice.call(document.querySelectorAll('.cpbtn')),ps=[].slice.call(document.querySelectorAll('.cpanel'));
function show(id){bs.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.c===id?'true':'false')});
 ps.forEach(function(p){if(p.dataset.c===id)p.removeAttribute('data-off');else p.setAttribute('data-off','')});}
bs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.c);
 if(innerWidth<760){var p=document.querySelector('.cpanel[data-c="'+b.dataset.c+'"]');if(p)p.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}})});
var on=bs.filter(function(b){return b.getAttribute('aria-pressed')==='true'})[0]||bs[0];if(on)show(on.dataset.c);
function decide(p,approve){var id=p.dataset.c,box=p.querySelector('textarea'),err=p.querySelector('.err');
 var notes=(box&&box.value.trim())||(approve?p.dataset.why:'');
 if(!notes){err.textContent='Add a one-line reason. It goes in the decision log.';if(box){box.closest('details').open=true;box.focus();}return;}
 var d={checkpoint:'cp3',approve:approve,picks:approve?[id]:[],reviewer:'',notes:notes};
 var line=(approve?'Approve cp3: '+id:'Send back cp3')+'. Reason: '+notes;
 function local(){err.innerHTML='';var pre=document.createElement('pre');pre.textContent=line;
  err.textContent='Paste this line in the chat with Claude:';err.after(pre);}
 if(!window.__ENGINE_API){local();return;}
 err.textContent='Recording…';
 fetch('/api/decide',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}).then(function(r){return r.json().then(function(j){return [r,j]})}).then(function(x){
  var r=x[0],j=x[1];if(!r.ok){err.textContent=j.error||'Could not record it. Tell Claude in the chat instead.';return;}
  ps.forEach(function(q){var a=q.querySelector('.approve');if(a){var m=document.createElement('p');m.className='done-msg';
   m.textContent=approve?'You approved '+id:'You sent it back';a.replaceWith(m);}});
  err.textContent=(j.next?'Next: '+j.next+'. Go back to the chat with Claude and say next.':'Go back to the chat with Claude.');})
 .catch(local);}
ps.forEach(function(p){var a=p.querySelector('.approve');if(a)a.addEventListener('click',function(){decide(p,true)});
 var s=p.querySelector('.send');if(s)s.addEventListener('click',function(){decide(p,false)});});})();
"""


def _maker(folder: Path) -> str:
    from . import rules
    m = rules.maker_of(folder)
    return "VideoClaw makes" if m == "videoclaw" else "You make"


def _plus() -> str:
    from .matrix import PLUS
    return PLUS


def build_cp3(folder: Path, proposal: dict, brand: str, demo: bool) -> str:
    from . import matrix as mx, media, scoring, scorecard
    from .run import Run
    st = (Run(folder)._load()["stages"].get("cp3") or {})
    decided = st.get("status") in ("approved", "rejected")
    picked = (st.get("picks") or [None])[0]
    try:
        cards = {c["id"]: c for c in scorecard.evaluate(folder)}
    except Exception:
        cards = {}
    concepts = {c.get("id"): c for c in _concepts_of(folder)}
    opts = []
    for o in proposal.get("options", []):
        cid = o.get("id")
        c = cards.get(cid)
        score = c["total"] if c else o.get("score")
        verdict = (c["verdict"] if c else "") or ""
        weak = ""
        if c:
            k, v = min(c["rows"].items(), key=lambda kv: kv[1][0])
            if v[0] < 4:
                weak = v[1][:1].upper() + v[1][1:]
        opts.append({"o": o, "id": cid, "score": score, "verdict": verdict, "weak": weak, "concept": concepts.get(cid)})
    opts.sort(key=lambda x: -(float(x["score"]) if x["score"] not in (None, "") else -1))
    rec = next((x for x in opts if x["o"].get("recommended")), opts[0] if opts else None)
    sel = picked if decided and picked else (rec["id"] if rec else None)
    lst, panels = [], []
    plus = _plus()
    for x in opts:
        o, cid = x["o"], x["id"]
        sub = cid + (", " + x["verdict"][:1].lower() + x["verdict"][1:] if x["verdict"] else "")
        sc = f"{round(float(x['score']))}" if x["score"] not in (None, "") else ""
        lst.append(f"<button type='button' class='cpbtn' data-c='{_e(cid)}' aria-pressed='{'true' if cid == sel else 'false'}'>"
                   f"<span class='s'>{_e(sc)}</span><span class='b'><span class='t'>{_e(o.get('title'))}</span><span class='u'>{_e(sub)}</span></span></button>")
        f = o.get("fields", {})
        rows = []
        for k, label in FIELD_ORDER:
            v = f.get(k) or (x["concept"] or {}).get(k)
            if v:
                if k == "awareness":
                    v = mx.STAGE_LABEL.get(str(v).lower(), v)
                rows.append((label, str(v)))
        watch = []
        if x["weak"]:
            watch.append(("Weakest point", x["weak"]))
        if o.get("risks"):
            watch.append(("Risk", o["risks"]))
        ev = "".join(f"<p>{_e(t)}</p>" for t in o.get("evidence", []))
        ev += media.players_for_sources(folder, o.get("sources"), "reviews", str(o.get("watch", "")))
        ev += "".join(f"<p><a href='{_e(s)}' target='_blank' rel='noopener'>Original video {i}</a></p>"
                      for i, s in enumerate([s for s in o.get("sources") or [] if str(s).startswith(("http://", "https://"))], 1))
        ang = ""
        hit = mx.angle_for(folder, x["concept"]) if x["concept"] else None
        if hit:
            r, rank, total, exact = hit
            near = "" if exact else " The closest angle for this buyer group."
            ang = (f"<details><summary>The angle behind it{plus}</summary><div class='ang'><p>{_e(r['angle'])}. Ranked {rank} of {total}, score {r['score']:g}.{_e(near)}</p>"
                   f"{mx.rows_html(mx.working(r), 'wk')}<a href='../visuals/matrix.html'>See it in the matrix</a> &middot; <a href='../visuals/scorecard.html'>Concept scorecard</a></div></details>")
        if decided:
            who = "Claude" if "claude" in str(st.get("reviewer") or "").lower() else "You"
            act = f"<p class='done-msg'>{who + ' approved ' + _e(picked) if st.get('status') == 'approved' else who + ' sent it back'}</p>"
            reason = ""
        else:
            act = f"<button type='button' class='approve'>Approve {_e(cid)}</button>"
            reason = (f"<details><summary>Add your reason, or send it back{plus}</summary><div class='why-in'>"
                      f"<label for='r-{_e(cid)}'>One line on why. Leave it empty to use the reason above.</label>"
                      f"<textarea id='r-{_e(cid)}'></textarea><button type='button' class='send'>Send it back</button></div></details>")
        panels.append(
            f"<section class='cpanel' data-c='{_e(cid)}' data-why='{_e(o.get('why') or ('Picked ' + str(cid)))}'{'' if cid == sel else ' data-off'} "
            f"data-comment='concept:{_e(cid)}' data-comment-label='Concept {_e(cid)}'>"
            f"<div class='hd'><span>Concept {_e(cid)}</span><h2>{_e(o.get('title'))}</h2><p>{_e(o.get('why'))}</p></div>{act}<p class='err' aria-live='polite'></p>"
            f"<div>{mx.rows_html(rows)}</div>"
            + "".join(f"<p class='watch'><strong>{_e(a)}:</strong> {_e(b)}</p>" for a, b in watch)
            + f"<div>{f'<details><summary>Evidence{plus}</summary><div class=ev>{ev}</div></details>' if ev else ''}{ang}{reason}</div></section>")
    lead = f"{_maker(folder)} one concept first."
    if rec:
        why = (rec["o"].get("why") or "").strip()
        lead += f" We recommend {rec['id']}" + (f": {why[:1].lower() + why[1:] if why[1:2].islower() else why}" if why else ".")
    if decided:
        nxt = Run(folder).next_stage()
        tail = " Go back to the chat with Claude and say next." if nxt and nxt.id in ("references", "cp3b") else ""
        by_claude = "claude" in str(st.get("reviewer") or "").lower()
        lead = ((f"Claude picked {picked} in test mode, following its recommendation." if by_claude else f"You picked {picked}.") + tail
                if st.get("status") == "approved" else "This was sent back. Claude will rework the concepts.")
    note = ("<p class='note'>Scores are out of 100 and show how ready each concept is. <a href='../visuals/scorecard.html'>How they're scored</a></p>" if cards else
            "<p class='note'>These scores come from the angle ranking. The concept scorecard, out of 100, replaces them once Claude runs it.</p>")
    body = (f"<div class='cplead'><h1>Pick one concept to test</h1><p>{_e(lead)}</p></div>"
            f"<div class='cpsplit'><div class='cplist' role='group' aria-label='Concepts'>{''.join(lst)}{note}</div>"
            f"<div class='cpwrap' aria-live='polite' aria-label='Selected concept'>{''.join(panels)}</div></div>")
    from . import matrix as mx2
    return theme.page(f"{brand}: pick one concept", body, brand=brand, crumb="Choose what to test", home="../journey.html", demo=demo,
                      extra_css=media.CSS + mx2.CLEAN_CSS + CP3_CSS, script=CP3_JS)
