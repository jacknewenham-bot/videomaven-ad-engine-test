"""One design system for every page a run produces: the journey map, decision pages, and stage visuals.

Dealt with the design-taste-frontend skill (tasteskill 2.5): palette teal-on-paper, type Albert Sans
with DM Mono for figures, radius soft. One ink, one accent, one button pair, one card, one hairline.
Hover lifts, a press, drawn focus rings, a hero entrance, and everything still under reduced motion.
"""

import html

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Albert+Sans:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">')

CSS = """
:root{
  --bg:#f7f9f8;--surface:#ebf0ee;--ink:#0d2f33;--teal:#06525c;--muted:#3f6a70;--rule:rgba(6,82,92,.16);--rule2:rgba(6,82,92,.08);
  --inv-bg:#06525c;--inv-ink:#f7f9f8;--inv-muted:#c1d0d2;--warn:#8a4b00;--warn-bg:#fff4e5;--bad:#9b2c22;--bad-bg:#fdecea;
  --font:"Albert Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"DM Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --r-lg:20px;--r-md:12px;--r-sm:8px;--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:48px;--s8:64px;
  --t-h1:clamp(30px,2.2vw + 18px,44px);--t-h2:clamp(22px,1vw + 16px,28px);--t-lead:18px;--t-body:16px;--t-small:14px;--t-label:13px;
  --wrap:1200px;--gut:clamp(16px,4vw,56px)
}
*,*::before,*::after{box-sizing:border-box;min-width:0}
html{color-scheme:light}
body{margin:0;background:var(--bg);color:var(--ink);font:400 var(--t-body)/1.55 var(--font);-webkit-font-smoothing:antialiased;letter-spacing:-.005em}
.wrap{max-width:var(--wrap);margin:0 auto;padding:0 var(--gut)}
h1{font:500 var(--t-h1)/1.08 var(--font);letter-spacing:-.025em;margin:0 0 var(--s3)}
h2{font:500 var(--t-h2)/1.2 var(--font);letter-spacing:-.015em;margin:0 0 var(--s4)}
h3{font:600 var(--t-body)/1.3 var(--font);margin:0 0 var(--s2)}
p{margin:0 0 var(--s3)}
a{color:var(--teal);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px}
a:hover{text-decoration-thickness:2px}
.muted{color:var(--muted)}
.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
.label{font:500 var(--t-label)/1.3 var(--font);color:var(--muted)}
.lead{font-size:var(--t-lead);line-height:1.5;max-width:62ch}
.measure{max-width:62ch}
.skip-link{position:absolute;left:-999px;top:8px;background:var(--ink);color:var(--bg);padding:8px 12px;border-radius:var(--r-sm);z-index:50}
.skip-link:focus{left:16px}

/* header */
.top{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--rule)}
.top .wrap{display:flex;align-items:center;gap:var(--s4);height:64px}
.top .brand{font-weight:600;letter-spacing:-.01em;white-space:nowrap}
.top .crumb{color:var(--muted);font-size:var(--t-small);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.top .spacer{flex:1}
.progress{display:flex;align-items:center;gap:var(--s3);font-size:var(--t-small);color:var(--muted);white-space:nowrap}
.progress i{display:block;width:120px;height:6px;border-radius:3px;background:var(--rule2);overflow:hidden}
.progress i b{display:block;height:100%;background:var(--teal);border-radius:3px;transition:width .6s cubic-bezier(.2,.7,.2,1)}
@media(max-width:720px){.top .crumb{display:none}.progress i{width:64px}.top .wrap{height:56px}}

/* hero */
.hero{padding:var(--s7) 0 var(--s6)}
.hero .kicker{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s3);align-items:center;margin-bottom:var(--s4)}
.pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border:1px solid var(--rule);border-radius:999px;font:500 var(--t-label)/1.2 var(--font);color:var(--muted);background:var(--bg)}
.pill.you{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.pill.teal{background:var(--teal);border-color:var(--teal);color:var(--inv-ink)}
.pill.warn{background:var(--warn-bg);border-color:transparent;color:var(--warn)}
[data-enter]{animation:enter .7s cubic-bezier(.2,.7,.2,1) both}
[data-enter="2"]{animation-delay:.08s}[data-enter="3"]{animation-delay:.16s}[data-enter="4"]{animation-delay:.24s}
@keyframes enter{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}

/* sections */
section{padding:var(--s6) 0}
section+section{border-top:1px solid var(--rule2)}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:var(--s4);flex-wrap:wrap;margin-bottom:var(--s4)}
.section-head h2{margin:0}

/* buttons */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:44px;padding:0 var(--s5);border-radius:var(--r-sm);border:1px solid var(--teal);font:500 16px/1 var(--font);color:var(--teal);background:transparent;cursor:pointer;text-decoration:none;transition:transform .15s,background .15s,color .15s,box-shadow .15s;white-space:nowrap}
.btn:hover{background:var(--surface)}
.btn:active{transform:translateY(1px) scale(.99)}
.btn.primary{background:var(--teal);color:var(--inv-ink)}
.btn.primary:hover{background:#074a53}
.btn.quiet{border-color:transparent}
.btn[disabled],.btn[aria-disabled="true"]{opacity:.45;cursor:not-allowed;transform:none}
.btn-row{display:flex;gap:var(--s3);flex-wrap:wrap;align-items:center}
:where(a,button,input,select,textarea,[tabindex]):focus-visible{outline:2px solid var(--teal);outline-offset:3px;border-radius:var(--r-sm)}

/* cards and grids */
.grid{display:grid;gap:var(--s4)}
.grid.c2{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
.grid.c3{grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}
.grid.c4{grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr))}
.card{background:var(--bg);border:1px solid var(--rule);border-radius:var(--r-md);padding:var(--s4) var(--s5);transition:transform .18s,box-shadow .18s,border-color .18s}
.card.lift:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(6,82,92,.08)}
.card.tint{background:var(--surface);border-color:transparent}
.card.inv{background:var(--inv-bg);color:var(--inv-ink);border-color:transparent}
.card.inv .muted,.card.inv .label{color:var(--inv-muted)}
.card.inv a{color:var(--inv-ink)}
.stat b{display:block;font:500 34px/1.05 var(--font);letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.stat span{display:block;color:var(--muted);font-size:var(--t-small);margin-top:4px}

/* flow boxes */
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:var(--s5) var(--s6);align-items:stretch}
.flow .step{position:relative;border:1px solid var(--rule);border-radius:var(--r-md);padding:var(--s4) var(--s5)}
.flow .step b{display:block;font:500 var(--t-label)/1.3 var(--font);color:var(--teal);margin-bottom:6px}
.flow .step ul{margin:0;padding-left:18px}
.flow .step li{margin:2px 0}
.flow .step.out{border:2px solid var(--teal);background:var(--surface)}
.flow .step:not(:last-child)::after{content:"";position:absolute;right:calc(-1 * var(--s6) + 10px);top:50%;width:14px;height:14px;border-top:1.5px solid var(--teal);border-right:1.5px solid var(--teal);transform:translateY(-50%) rotate(45deg)}
@media(max-width:720px){.flow .step:not(:last-child)::after{right:50%;top:auto;bottom:-20px;transform:translateX(50%) rotate(135deg)}}

/* bars */
.bars{display:grid;gap:10px}
.bars .row{display:grid;grid-template-columns:minmax(0,16em) minmax(0,1fr) 6em;gap:var(--s3);align-items:center;font-size:var(--t-small)}
.bars .row i{display:block;height:14px;border-radius:7px;background:var(--rule2);overflow:hidden}
.bars .row i b{display:block;height:100%;background:var(--rule);border-radius:7px;width:0;transition:width .9s cubic-bezier(.2,.7,.2,1)}
.bars .row.h i b{background:var(--teal)}
.bars .row.h{font-weight:500}
.bars .row em{font-style:normal;color:var(--muted);text-align:right;font-family:var(--mono)}

/* tables */
.scroll{overflow-x:auto;border:1px solid var(--rule);border-radius:var(--r-md)}
table{border-collapse:collapse;width:100%;font-size:var(--t-small)}
th,td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid var(--rule2)}
th{font-weight:600;color:var(--muted);font-size:var(--t-label);background:var(--surface);position:sticky;top:0}
tr:last-child td{border-bottom:0}
tbody tr:hover td{background:rgba(6,82,92,.03)}

/* options (decision pages) */
.options{display:grid;gap:var(--s4);grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr))}
.opt{position:relative;display:block;border:1px solid var(--rule);border-radius:var(--r-md);padding:var(--s4) var(--s5) var(--s4);background:var(--bg);cursor:pointer;transition:transform .18s,box-shadow .18s,border-color .18s,background .18s}
.opt:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(6,82,92,.08)}
.opt.rec{border-color:var(--teal)}
.opt input{position:absolute;opacity:0;pointer-events:none}
.opt .box{position:absolute;top:18px;right:18px;width:22px;height:22px;border:1.5px solid var(--teal);border-radius:6px;display:grid;place-items:center;background:var(--bg);transition:background .15s}
.opt.radio .box{border-radius:50%}
.opt .box::after{content:"";width:10px;height:6px;border-left:2.5px solid var(--bg);border-bottom:2.5px solid var(--bg);transform:rotate(-45deg) translate(1px,-1px);opacity:0}
.opt:has(input:checked){background:var(--surface);border-color:var(--teal);box-shadow:inset 0 0 0 1px var(--teal)}
.opt:has(input:checked) .box{background:var(--teal)}
.opt:has(input:checked) .box::after{opacity:1}
.opt:has(input:focus-visible){outline:2px solid var(--teal);outline-offset:3px}
.opt .id{font-family:var(--mono);font-size:var(--t-label);color:var(--muted)}
.opt .title{display:block;font:600 18px/1.3 var(--font);letter-spacing:-.01em;margin:4px 48px 6px 0}
.opt .why{margin:0 0 var(--s3)}
.opt .score{display:flex;align-items:center;gap:var(--s3);margin:var(--s3) 0;font-size:var(--t-label);color:var(--muted)}
.opt .score i{flex:1;height:6px;border-radius:3px;background:var(--rule2);overflow:hidden}
.opt .score i b{display:block;height:100%;background:var(--teal);border-radius:3px}
.opt .score em{font-style:normal;font-family:var(--mono)}
.opt dl{margin:var(--s3) 0 0;display:grid;grid-template-columns:auto 1fr;gap:4px 12px;font-size:var(--t-small)}
.opt dt{color:var(--muted)}.opt dt::first-letter{text-transform:uppercase}
.opt dd{margin:0}
.opt .risk{color:var(--warn);background:var(--warn-bg);border-radius:var(--r-sm);padding:6px 10px;font-size:var(--t-small);margin-top:var(--s3)}
.opt details{margin-top:var(--s3);font-size:var(--t-small)}
.opt summary{cursor:pointer;color:var(--teal);font-weight:500;list-style:none}
.opt summary::before{content:"+ ";font-family:var(--mono)}
.opt details[open] summary::before{content:"\\2212  "}
.opt details ul{margin:6px 0 0;padding-left:18px}
.opt .links{display:flex;gap:var(--s3);flex-wrap:wrap;margin-top:var(--s2);font-size:var(--t-small)}
.rec-tag{display:inline-block;margin-left:10px;font:500 var(--t-label)/1.2 var(--font);color:var(--teal);margin-bottom:4px}

/* consider cards */
.consider{counter-reset:c}
.consider .card{position:relative;padding-left:56px}
.consider .card::before{counter-increment:c;content:counter(c);position:absolute;left:18px;top:18px;width:26px;height:26px;border-radius:50%;background:var(--teal);color:var(--inv-ink);display:grid;place-items:center;font:600 13px/1 var(--font)}

/* path */
.path{display:flex;flex-wrap:wrap;gap:var(--s2);align-items:center}
@media(max-width:720px){.path{flex-direction:column;align-items:stretch}.path .arrow{text-align:center;transform:rotate(90deg)}}
.path .node{border:1px solid var(--rule);border-radius:var(--r-sm);padding:8px 12px;font-size:var(--t-small);background:var(--bg)}
.path .node b{display:block;font-weight:600}
.path .node span{color:var(--muted)}
.path .arrow{color:var(--teal);font-family:var(--mono)}
.path .node.here{border-color:var(--teal);background:var(--surface)}

/* decision bar */
.decide{position:sticky;bottom:0;z-index:9;background:var(--bg);border-top:1px solid var(--rule);padding:var(--s3) 0 calc(var(--s3) + env(safe-area-inset-bottom))}
.decide .wrap{display:grid;grid-template-columns:1fr auto;gap:var(--s3) var(--s4);align-items:center}
.decide .picked{font-size:var(--t-small);color:var(--muted)}
.decide .picked b{color:var(--ink);font-weight:600}
.decide .fields{display:grid;grid-template-columns:minmax(0,160px) minmax(0,1fr);gap:var(--s2);grid-column:1/-1}
.decide input,.decide textarea{font:400 var(--t-body)/1.4 var(--font);color:var(--ink);background:var(--bg);border:1px solid var(--rule);border-radius:var(--r-sm);padding:10px 12px;width:100%}
.decide textarea{resize:vertical;min-height:44px}
.decide .err{color:var(--bad);font-size:var(--t-small);min-height:1.2em;grid-column:1/-1}
.result{grid-column:1/-1;display:none;background:var(--surface);border-radius:var(--r-md);padding:var(--s4)}
.result.show{display:block}
.result pre{margin:0;white-space:pre-wrap;font:400 13px/1.5 var(--mono)}
.result .btn-row{margin-top:var(--s3)}
@media(max-width:720px){.decide .wrap{grid-template-columns:1fr}.decide .fields{grid-template-columns:1fr}}

/* journey */
.phases{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:4px;margin:var(--s4) 0}
.phases a{display:block;text-decoration:none;color:var(--muted);font:500 var(--t-label)/1.3 var(--font);padding:10px 0 0;border-top:3px solid var(--rule2);transition:border-color .2s,color .2s}
.phases a.done{border-top-color:var(--teal);color:var(--teal)}
.phases a.now{border-top-color:var(--ink);color:var(--ink)}
.phases a:hover{color:var(--ink)}
@media(max-width:720px){.phases{grid-template-columns:repeat(4,minmax(0,1fr))}}
.cols{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:var(--s4)}
.ph h3{color:var(--teal);font-size:var(--t-label);font-weight:600;margin:0 0 var(--s3);padding-bottom:var(--s2);border-bottom:1px solid var(--rule2)}
.st{display:block;border:1px solid var(--rule);border-radius:var(--r-sm);padding:10px 12px;margin-bottom:var(--s2);font-size:var(--t-small);background:var(--bg);text-decoration:none;color:var(--ink);transition:transform .18s,box-shadow .18s}
a.st:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(6,82,92,.08)}
.st b{display:block;font-weight:600}
.st small{display:block;color:var(--muted);margin-top:2px;font-size:var(--t-label)}
.st.done{opacity:.72}.st.done b::before{content:"\\2713  ";color:var(--teal)}
.st.now{border:2px solid var(--ink)}
.st.chk{border-style:dashed}
.st.rej{border-color:var(--bad);background:var(--bad-bg)}
.st.skip{opacity:.45;border-style:dotted}.st.skip b{text-decoration:line-through}
.next-up{display:grid;grid-template-columns:1fr auto;gap:var(--s4);align-items:center}
@media(max-width:720px){.next-up{grid-template-columns:1fr}}
footer{padding:var(--s6) 0 var(--s8);color:var(--muted);font-size:var(--t-small)}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.bars .row i b{width:var(--w)!important}}
"""


def e(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def page(title: str, body: str, brand: str = "", crumb: str = "", progress: tuple = None, extra_css: str = "", script: str = "") -> str:
    prog = ""
    if progress:
        done, total = progress
        pct = round(100 * done / total) if total else 0
        prog = f"<div class='progress'><span>{done} of {total} done</span><i><b style='width:{pct}%'></b></i></div>"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>{FONTS}<style>{CSS}{extra_css}</style></head><body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><span class="brand">{e(brand or 'Ad engine')}</span><span class="crumb">{crumb}</span><span class="spacer"></span>{prog}</div></header>
<main id="main">{body}</main>
<footer><div class="wrap">Every number and quote on this page comes from the run's research files.</div></footer>
<script>{script}</script></body></html>"""


BARS_SCRIPT = """
requestAnimationFrame(()=>{document.querySelectorAll('.bars .row i b').forEach(b=>{b.style.width=b.style.getPropertyValue('--w')||b.dataset.w;});});
"""
