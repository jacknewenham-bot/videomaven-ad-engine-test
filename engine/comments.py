"""Comments on any part of any page in the run, read and answered by Claude.

In the dashboard, every card, step, checkpoint, video, and table row has a Comment button,
and each page has a Comments panel. Comments are saved in RUN/comments.jsonl.

    python -m engine comments RUN                     open comments, grouped by page
    python -m engine comments RUN --all               every comment, with replies
    python -m engine comments RUN --reply ID "text"   answer it (it stays open)
    python -m engine comments RUN --resolve ID [--reply "text"]   answer and close it

Claude checks open comments before every stage and at every checkpoint, acts on them,
replies, and resolves them. Replies show on the page under the comment.
"""

import json
import time
import uuid
from pathlib import Path

FILE = "comments.jsonl"


def _path(folder) -> Path:
    return Path(folder) / FILE


def _events(folder) -> list:
    p = _path(folder)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _append(folder, event: dict) -> None:
    with _path(folder).open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def add(folder, page: str, text: str, anchor: str = "", label: str = "", author: str = "") -> dict:
    text = str(text or "").strip()
    if not text:
        raise ValueError("Write something first.")
    if len(text) > 4000:
        raise ValueError("Keep a comment under 4,000 characters.")
    c = {"type": "comment", "id": uuid.uuid4().hex[:6], "page": str(page or "")[:200], "anchor": str(anchor or "")[:200],
         "label": str(label or "")[:200], "text": text, "author": str(author or "You")[:60], "at": time.strftime("%Y-%m-%d %H:%M")}
    _append(folder, c)
    return c


def reply(folder, cid: str, text: str, resolve: bool = False, author: str = "Claude") -> dict:
    ids = {c["id"] for c in all_comments(folder)}
    if cid not in ids:
        raise ValueError(f"No comment {cid}. List them: python -m engine comments {folder}")
    e = {"type": "resolve" if resolve else "reply", "id": cid, "text": str(text or "").strip(), "author": author, "at": time.strftime("%Y-%m-%d %H:%M")}
    _append(folder, e)
    return e


def all_comments(folder, page: str = None) -> list:
    comments, order = {}, []
    for e in _events(folder):
        if e.get("type") == "comment":
            comments[e["id"]] = dict(e, replies=[], status="open")
            order.append(e["id"])
        elif e.get("id") in comments:
            c = comments[e["id"]]
            if e.get("text"):
                c["replies"].append({"text": e["text"], "author": e.get("author", "Claude"), "at": e.get("at", "")})
            if e.get("type") == "resolve":
                c["status"] = "resolved"
    out = [comments[i] for i in order]
    return [c for c in out if page is None or c["page"] == page]


def open_comments(folder) -> list:
    return [c for c in all_comments(folder) if c["status"] == "open"]


def text_list(folder, show_all: bool = False) -> str:
    cs = all_comments(folder) if show_all else open_comments(folder)
    if not cs:
        return "No open comments." if not show_all else "No comments yet."
    lines, page = [], None
    for c in sorted(cs, key=lambda c: (c["page"], c["at"])):
        if c["page"] != page:
            page = c["page"]
            lines.append(f"\n{page or '(page)'}")
        on = f" on {c['label'] or c['anchor']}" if (c["label"] or c["anchor"]) else ""
        lines.append(f"  [{c['id']}] {c['author']}{on}, {c['at']}{' (resolved)' if c['status'] == 'resolved' else ''}:")
        lines.append(f"      {c['text']}")
        for r in c["replies"]:
            lines.append(f"      > {r['author']}: {r['text']}")
    lines.append(f"\nReply: python -m engine comments {folder} --resolve ID --reply \"what you changed\"")
    return "\n".join(lines).lstrip("\n")


# Injected into every page the dashboard serves.
UI = r"""
<style>
.cm-btn{position:absolute;top:8px;right:8px;z-index:5;font:600 12px/1 Figtree,Arial,sans-serif;padding:6px 10px;border-radius:999px;border:1px solid rgba(20,21,26,.24);background:#fff;color:#14151a;cursor:pointer;opacity:0;transition:opacity .15s}
.cm-host{position:relative}
.cm-host:hover>.cm-btn,.cm-host:focus-within>.cm-btn,.cm-btn.has{opacity:1}
.cm-btn.has{background:#cbf3d9;border-color:#347a50}
.cm-fab{position:fixed;right:20px;bottom:20px;z-index:60;font:600 14px/1 Figtree,Arial,sans-serif;padding:13px 18px;border-radius:999px;border:0;background:#14151a;color:#f1ede1;cursor:pointer;box-shadow:0 6px 24px rgba(0,0,0,.25)}
.cm-fab b{background:#cbf3d9;color:#14151a;border-radius:999px;padding:2px 8px;margin-left:8px}
.cm-panel{position:fixed;right:20px;bottom:80px;z-index:61;width:min(400px,calc(100vw - 40px));max-height:min(70vh,640px);display:none;flex-direction:column;background:#f1ede1;border:1px solid rgba(20,21,26,.24);border-radius:18px;box-shadow:0 16px 48px rgba(0,0,0,.25);font:15px/1.45 Figtree,Arial,sans-serif;color:#14151a}
.cm-panel.on{display:flex}
.cm-head{display:flex;justify-content:space-between;align-items:center;padding:14px 16px;border-bottom:1px solid rgba(20,21,26,.16)}
.cm-head b{font-size:15px}
.cm-head button{border:0;background:none;font-size:20px;cursor:pointer;color:#52544e}
.cm-list{overflow:auto;padding:8px 16px;flex:1}
.cm-item{padding:10px 0;border-bottom:1px solid rgba(20,21,26,.1)}
.cm-item small{color:#52544e;font-size:12px;display:block}
.cm-item .on{display:inline-block;font-size:11px;background:#fff;border:1px solid rgba(20,21,26,.16);border-radius:999px;padding:1px 8px;margin:2px 0 4px}
.cm-item p{margin:2px 0}
.cm-item .rep{margin:6px 0 0 10px;padding-left:10px;border-left:3px solid #cbf3d9;font-size:14px}
.cm-item.done{opacity:.6}
.cm-form{padding:12px 16px 16px;border-top:1px solid rgba(20,21,26,.16);display:grid;gap:8px}
.cm-form .to{font-size:12px;color:#52544e}
.cm-form .to button{border:0;background:none;color:#347a50;cursor:pointer;font-size:12px;text-decoration:underline}
.cm-form textarea{width:100%;min-height:76px;resize:vertical;border:1px solid rgba(20,21,26,.24);border-radius:12px;padding:10px;font:inherit;background:#fff;box-sizing:border-box}
.cm-form input{border:1px solid rgba(20,21,26,.24);border-radius:999px;padding:8px 12px;font:inherit;background:#fff}
.cm-form .row{display:flex;gap:8px}
.cm-form .row input{flex:1;min-width:0}
.cm-form .row button{border:0;border-radius:999px;padding:9px 16px;background:#cbf3d9;font:600 14px Figtree,Arial,sans-serif;cursor:pointer}
.cm-empty{color:#52544e;font-size:14px;padding:8px 0}
@media (max-width:600px){.cm-panel{right:10px;left:10px;width:auto;bottom:74px}.cm-btn{opacity:1;padding:5px 8px}}
@media print{.cm-btn,.cm-fab,.cm-panel{display:none!important}}
</style>
<script>
(function(){
  var PAGE=location.pathname.replace(/^\/+/,'')||'journey.html';
  var TOUCH=window.matchMedia&&matchMedia('(hover: none)').matches;
  // On touch screens, only the things people decide on get a button; every page still has the Comments panel.
  var SEL=TOUCH?'[data-comment],.gate,.step,.vcard,.opt,tbody tr':'[data-comment],.gate,.step,.vcard,.opt,.card,.angle,.searched li,tbody tr';
  var all=[], target=null;
  function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function keyOf(el){
    if(el.dataset.comment) return el.dataset.comment;
    var t=(el.innerText||'').replace(/\s+/g,' ').trim().slice(0,60).toLowerCase();
    return 'el:'+t.replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  }
  function labelOf(el){
    if(el.dataset.commentLabel) return el.dataset.commentLabel;
    var h=el.querySelector('h1,h2,h3,.t,b,strong,td');
    return ((h&&h.innerText)||el.innerText||'').replace(/\s+/g,' ').trim().slice(0,70);
  }
  var fab=document.createElement('button');fab.className='cm-fab';fab.type='button';fab.setAttribute('aria-expanded','false');
  var panel=document.createElement('div');panel.className='cm-panel';panel.setAttribute('role','dialog');panel.setAttribute('aria-label','Comments');
  panel.innerHTML='<div class="cm-head"><b>Comments on this page</b><button type="button" aria-label="Close">×</button></div><div class="cm-list"></div>'+
    '<form class="cm-form"><div class="to"></div><textarea required placeholder="What should change? Claude reads every comment before the next step."></textarea>'+
    '<div class="row"><input placeholder="Your name" aria-label="Your name"><button type="submit">Comment</button></div></form>';
  document.body.appendChild(fab);document.body.appendChild(panel);
  var list=panel.querySelector('.cm-list'),form=panel.querySelector('form'),ta=form.querySelector('textarea'),nm=form.querySelector('input'),to=form.querySelector('.to');
  try{nm.value=localStorage.getItem('wma-name')||'';}catch(e){}
  window.__cmBusy=function(){return panel.classList.contains('on')&&ta.value.trim().length>0;};
  function setTarget(el){
    target=el?{anchor:keyOf(el),label:labelOf(el)}:null;
    to.innerHTML=target?('On: <b>'+esc(target.label)+'</b> <button type="button">comment on the whole page instead</button>'):'On: the whole page';
    var b=to.querySelector('button');if(b)b.onclick=function(){setTarget(null);};
  }
  function open(el){panel.classList.add('on');fab.setAttribute('aria-expanded','true');setTarget(el||null);render();ta.focus();}
  function close(){panel.classList.remove('on');fab.setAttribute('aria-expanded','false');}
  fab.onclick=function(){panel.classList.contains('on')?close():open(null);};
  panel.querySelector('.cm-head button').onclick=close;
  function render(){
    var mine=all.filter(function(c){return c.page===PAGE;});
    var openN=mine.filter(function(c){return c.status==='open';}).length;
    fab.innerHTML='Comments'+(mine.length?'<b>'+mine.length+'</b>':'');
    var show=target?mine.filter(function(c){return c.anchor===target.anchor;}):mine;
    list.innerHTML=show.length?show.map(function(c){
      return '<div class="cm-item'+(c.status==='resolved'?' done':'')+'"><small>'+esc(c.author)+' · '+esc(c.at)+(c.status==='resolved'?' · resolved':'')+'</small>'+
        (c.label?'<span class="on">'+esc(c.label)+'</span>':'')+'<p>'+esc(c.text)+'</p>'+
        c.replies.map(function(r){return '<div class="rep"><small>'+esc(r.author)+' · '+esc(r.at)+'</small>'+esc(r.text)+'</div>';}).join('')+'</div>';
    }).join(''):'<p class="cm-empty">'+(target?'No comments here yet.':'No comments on this page yet. Hover any card, step, video, or row and press Comment.')+'</p>';
    document.querySelectorAll('.cm-btn').forEach(function(b){
      var n=mine.filter(function(c){return c.anchor===b.dataset.key&&c.status==='open';}).length;
      b.textContent=n?('Comment · '+n):'Comment';b.classList.toggle('has',n>0);
    });
  }
  function attach(){
    document.querySelectorAll(SEL).forEach(function(el){
      if(el.closest('.cm-panel')||el.querySelector(':scope>.cm-btn')) return;
      if(el.parentElement&&el.parentElement.closest(SEL)&&!el.dataset.comment&&el.tagName!=='TR') return;
      if(el.tagName==='TR'){var td=el.lastElementChild;if(!td)return;td.classList.add('cm-host');var b0=document.createElement('button');b0.type='button';b0.className='cm-btn';b0.dataset.key=keyOf(el);b0.textContent='Comment';b0.onclick=function(e){e.preventDefault();e.stopPropagation();open(el);};td.appendChild(b0);return;}
      el.classList.add('cm-host');
      var b=document.createElement('button');b.type='button';b.className='cm-btn';b.dataset.key=keyOf(el);b.textContent='Comment';
      b.onclick=function(e){e.preventDefault();e.stopPropagation();open(el);};
      el.appendChild(b);
    });
  }
  function load(){fetch('/api/comments',{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){all=j.comments||[];render();}).catch(function(){});}
  form.onsubmit=function(e){
    e.preventDefault();var text=ta.value.trim();if(!text)return;
    try{localStorage.setItem('wma-name',nm.value.trim());}catch(err){}
    fetch('/api/comment',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({page:PAGE,anchor:target?target.anchor:'',label:target?target.label:'',text:text,author:nm.value.trim()||'You'})})
      .then(function(r){return r.json();}).then(function(j){if(j.error){alert(j.error);return;}ta.value='';load();});
  };
  function lift(){
    // keep the Comments button clear of any bar stuck to the bottom of the page (the decision bar)
    var h=0;document.querySelectorAll('body *').forEach(function(el){
      if(el===fab||el===panel||panel.contains(el))return;var cs=getComputedStyle(el);
      if((cs.position==='sticky'||cs.position==='fixed')&&cs.bottom==='0px'){var r=el.getBoundingClientRect();if(r.bottom>=innerHeight-2)h=Math.max(h,r.height);}
    });
    fab.style.bottom=(20+h)+'px';panel.style.bottom=(80+h)+'px';
  }
  attach();load();lift();setInterval(load,5000);addEventListener('resize',lift);addEventListener('scroll',function(){clearTimeout(lift._t);lift._t=setTimeout(lift,120);},{passive:true});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&panel.classList.contains('on'))close();});
})();
</script>
"""
