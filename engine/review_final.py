"""The final review: every check, run once more over the finished plan before it ships.

    ./wma final RUN

`export` runs this first and refuses to write plan.md while anything blocking fails.
The stages ran these checks as they went; this catches anything edited since.

Checks, in order:
1. Every stage done, every checkpoint approved (none rejected, none pending).
2. Concepts pass the meta-ad-concepts rules and the diversity test.
3. Every script passes the meta-ad-copy rules.
4. Every script passes the four Vale layers (ai-tells, Fiction, Voices + Human, AvoidAIWriting).
5. The brief is one concept, one source video, one skill, with a remake row per shot and
   every script line placed in a shot.
6. The brief's script lines match the approved script file word for word.
7. VideoClaw mode: no stage, script, or brief asks anyone to film or record.
8. The chosen concept's production needs are within production.json.

Writes RUN/research/final-review.md and prints the table. Exit 1 if anything blocks.
"""

import json
import re
import shutil
from pathlib import Path

from . import brief as brief_mod
from . import diversity, lint, production, rules, style
from .run import APPROVED, DONE, REJECTED, SKIPPED, Run
from .stages import STAGES


def _row(ok, check, detail="", block=True):
    return {"ok": bool(ok), "check": check, "detail": detail, "block": block}


def plan_scripts(run_folder) -> tuple:
    """(scripts in the plan, scripts left over from an earlier concept). The plan's scripts are the concept picked at checkpoint 3."""
    folder = Path(run_folder)
    allf = sorted((folder / "scripts").glob("*.md")) if (folder / "scripts").exists() else []
    st = json.loads((folder / "state.json").read_text(encoding="utf-8")) if (folder / "state.json").exists() else {}
    picks = set((st.get("stages", {}).get("cp3") or {}).get("picks") or [])
    if not picks:
        return allf, []
    keep = [f for f in allf if f.stem in picks]
    return keep, [f for f in allf if f not in keep]


def run_checks(run_folder) -> list:
    folder = Path(run_folder)
    run = Run(folder)
    state = run._load()
    out = []
    maker = run.mode()

    # 1. Completeness. The plan is done at checkpoint 4; the video and launch come after it.
    statuses = dict((s.id, st) for s, st in run.status())
    order = [s.id for s in STAGES]
    plan_part = [s for s in STAGES if order.index(s.id) <= order.index("cp4")]
    after = [s for s in STAGES if order.index(s.id) > order.index("cp4")]
    pending = [s.name for s in plan_part if statuses[s.id] not in (DONE, APPROVED, SKIPPED)]
    rejected = [s.name for s in STAGES if statuses[s.id] == REJECTED]
    out.append(_row(not pending and not rejected, "Every plan stage done and checkpoints 1 to 4 approved",
                    ("Still open: " + "; ".join(pending)) if pending else ("Sent back: " + "; ".join(rejected)) if rejected
                    else f"All {sum(1 for s in plan_part if s.kind == 'checkpoint' and statuses[s.id] != SKIPPED)} plan checkpoints approved"))
    later = [s.name for s in after if statuses[s.id] not in (DONE, APPROVED, SKIPPED)]
    out.append(_row(True, "After the plan: video and launch", ("Still to come: " + "; ".join(later)) if later else "Video made, approved, and launched", block=False))

    # 1b. Every decision points at the same ad
    picks3 = state["stages"].get("cp3", {}).get("picks") or []
    bj0 = folder / "brief.json"
    b0 = json.loads(bj0.read_text(encoding="utf-8")) if bj0.exists() else {}
    bcid = (b0.get("concept") or {}).get("id", "")
    out.append(_row(bool(picks3) and bcid in picks3, "The brief is for the concept picked at checkpoint 3",
                    f"Checkpoint 3: {', '.join(picks3) or 'nothing'}. Brief: {bcid or 'none'}." + ("" if bcid in picks3 else " Rebuild the brief for the picked concept.")))
    sj0 = folder / "style.json"
    picks3b = state["stages"].get("cp3b", {}).get("picks") or []
    if sj0.exists() or picks3b:
        prim = ((json.loads(sj0.read_text(encoding="utf-8")) if sj0.exists() else {}).get("primary") or {}).get("id", "")
        out.append(_row(bool(prim) and prim in picks3b, "The video to copy is the one picked at checkpoint 3b",
                        f"Checkpoint 3b: {', '.join(picks3b) or 'nothing'}. style.json: {prim or 'none'}."))
        if sj0.exists():
            from . import media
            srcs = ((json.loads(sj0.read_text(encoding="utf-8")).get("primary") or {}).get("sources") or [])
            unwatched = [x for x in srcs if not media.find(folder, x)]
            out.append(_row(bool(srcs) and not unwatched, "The video to copy was watched, with its shots measured",
                            ("Not watched: " + ", ".join(unwatched[:2]) + ". Watch it with ./wma watch --source, or pick a watched one at checkpoint 3b.")
                            if unwatched else ("Watched" if srcs else "style.json names no source video")))
    cp4 = state["stages"].get("cp4", {})
    if cp4.get("status") == APPROVED:
        picks4 = cp4.get("picks") or []
        out.append(_row(bcid in picks4, "Checkpoint 4 approved the script for the picked concept",
                        f"Checkpoint 4: {', '.join(picks4) or 'nothing'}. Brief: {bcid or 'none'}."))
        then = cp4.get("hashes") or {}
        now = run.fingerprints(picks4)
        changed = [k for k, v in then.items() if now.get(k) != v]
        out.append(_row(bool(then) and not changed, "Script, brief, video to copy, and concepts unchanged since checkpoint 4",
                        ("Changed after approval: " + ", ".join(changed) + ". Approve checkpoint 4 again.") if changed
                        else ("Same as approved" if then else "Checkpoint 4 was approved before fingerprints existed. Approve it again.")))

    # 1c. The video exists once its stage is done
    vstage = "edit" if maker == "film" else "videoclaw"
    if statuses.get(vstage) == DONE:
        skipped = state["stages"].get(vstage, {}).get("skipped")
        vids = [f for f in (folder / "cuts").glob("*") if f.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm")] if (folder / "cuts").exists() else []
        out.append(_row(bool(vids) or bool(skipped), "The video is in cuts/",
                        f"{len(vids)} video file(s)" if vids else (f"Skipped: {skipped}" if skipped else "cuts/ is empty")))

    # 2. Concepts
    cf = folder / "concepts.json"
    concepts = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else []
    if concepts:
        res = rules.check_concepts(concepts)
        s = rules.summarize(res)
        out.append(_row(not s["blocking"], "Concepts follow the meta-ad-concepts rules",
                        f"{s['passed']} of {s['total']} rules pass" + ("" if not s["blocking"] else ": " + "; ".join(r["fix"] for r in s["blocking"][:3]))))
        d = diversity.check(concepts)
        out.append(_row(d["passes"], "Concepts pass the diversity test", "; ".join(d["gaps"]) or f"{d['counts']['concepts']} distinct concepts"))
    else:
        out.append(_row(False, "Concepts follow the meta-ad-concepts rules", "concepts.json is missing"))

    # 3 and 4. Scripts
    scripts, leftover = plan_scripts(folder)
    out.append(_row(bool(scripts), "A script for the concept picked at checkpoint 3", f"{', '.join(s.stem for s in scripts)}" if scripts else "No script for the picked concept in scripts/"))
    if leftover:
        out.append(_row(False, "Scripts from an earlier concept are left out of the plan",
                        ", ".join(s.name for s in leftover) + " stay in scripts/ but aren't in plan.md or the review.", block=False))
    vale = shutil.which("vale")
    corpus = rules.research_text(folder)
    for sf in scripts:
        text = sf.read_text(encoding="utf-8")
        res = rules.check_script(text, maker) + rules.check_sources(text, corpus)
        s = rules.summarize(res)
        out.append(_row(not s["blocking"], f"{sf.stem}: meta-ad-copy rules",
                        f"{s['passed']} of {s['total']} pass" + ("" if not s["blocking"] else ": " + "; ".join(r["rule"] for r in s["blocking"][:3]))))
        if vale:
            alerts = lint.run_vale(sf)
            out.append(_row(not alerts, f"{sf.stem}: Vale, four layers",
                            "0 alerts" if not alerts else f"{len(alerts)} alert(s): " + "; ".join(f"line {a['line']} {a['rule']}" for a in alerts[:3])))
        else:
            out.append(_row(False, f"{sf.stem}: Vale, four layers", "Vale isn't installed, so the writing check didn't run. Install it and run again.", block=False))

    # 5 and 6. Brief
    bj = folder / "brief.json"
    bmd = folder / "videoclaw-brief.md"
    if bj.exists():
        b = json.loads(bj.read_text(encoding="utf-8"))
        sj = folder / "style.json"
        if not b.get("style") and sj.exists():
            b["style"] = json.loads(sj.read_text(encoding="utf-8"))
        b.setdefault("maker", maker)
        problems = brief_mod.validate(b)
        for r in rules.check_pace(b):
            out.append(_row(r["ok"], r["rule"], r["fix"] if not r["ok"] else "Fits", block=False))
        out.append(_row(not problems and bmd.exists(), "Brief: one concept, one source video, remake row per shot, every line placed",
                        "; ".join(problems[:3]) if problems else ("videoclaw-brief.md written" if bmd.exists() else "videoclaw-brief.md not built yet")))
        if not problems and bmd.exists():
            fresh = brief_mod.to_markdown(brief_mod.prepare(folder, json.loads(bj.read_text(encoding="utf-8"))))
            stale = bmd.read_text(encoding="utf-8") != fresh
            if stale:
                bmd.write_text(fresh, encoding="utf-8")  # VideoClaw always gets what brief.json says
            out.append(_row(True, "videoclaw-brief.md matches brief.json", "Rebuilt from brief.json just now" if stale else "Up to date"))
        said = [str(r.get("said", "")).strip() for r in b.get("remake", []) if str(r.get("said", "")).strip()]
        sfile = folder / "scripts" / f"{(b.get('concept') or {}).get('id', '')}.md"
        if said and sfile.exists():
            stext = sfile.read_text(encoding="utf-8").lower()
            off = [x for x in said if x.lower() not in stext]
            out.append(_row(not off, "Every line said in the remake map is in the approved script",
                            "All placed" if not off else "Not in the script: " + "; ".join(off[:2])))
        cid = (b.get("concept") or {}).get("id", "")
        sf = folder / "scripts" / f"{cid}.md"
        if sf.exists():
            text = sf.read_text(encoding="utf-8").lower()
            sc = b.get("script") or {}
            lines = [sc.get("hook", "")] + list(sc.get("lines", [])) + [sc.get("cta", "")]
            missing = [l for l in lines if l and l.lower() not in text]
            out.append(_row(not missing, "Brief's script lines match the approved script, word for word",
                            "Matched" if not missing else "Not in the script file: " + "; ".join(missing[:2])))
        else:
            out.append(_row(False, "Brief's script lines match the approved script", f"No script file for {cid or 'the concept'}"))
    else:
        out.append(_row(False, "Brief: one concept, one source video", "brief.json is missing"))

    # 7. No filming asks in VideoClaw mode
    if maker == "videoclaw":
        asks = []
        for f in [bmd, *scripts, folder / "assets.md"]:  # not plan.md: export rewrites it
            if f.exists():
                for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
                    if line.lstrip().startswith("#"):
                        continue
                    if rules.asks_to_film(line) and not re.search(r"nothing (is )?filmed|not filmed|never ask|no filming|nobody films|recordings?\b", line, re.I):
                        asks.append(f"{f.name}:{n}")
        out.append(_row(not asks, "VideoClaw mode: nothing asks the brand to film or record", "Clean" if not asks else "; ".join(asks[:4])))

    # 8. Production fit
    pf = folder / "production.json"
    if pf.exists() and concepts:
        prof = json.loads(pf.read_text(encoding="utf-8"))
        picked = state["stages"].get("cp3", {}).get("picks") or []
        chosen = [c for c in concepts if c.get("id") in picked] or concepts[:1]
        blocked = [f"{r['id']}: needs {', '.join(r['missing'])}" for r in production.feasible(chosen, prof) if not r["ok"]]
        out.append(_row(not blocked, "The chosen concept fits what production.json allows", "; ".join(blocked) or "Fits"))

    return out


def report(results: list) -> str:
    blocking = [r for r in results if not r["ok"] and r["block"]]
    warn = [r for r in results if not r["ok"] and not r["block"]]
    head = "Ready to ship." if not blocking else f"{len(blocking)} check(s) blocking."
    lines = [f"# Final review: {head}", "", "| | Check | Detail |", "| --- | --- | --- |"]
    for r in results:
        mark = "pass" if r["ok"] else ("FAIL" if r["block"] else "warn")
        lines.append(f"| {mark} | {r['check']} | {r['detail']} |")
    if warn:
        lines += ["", "Warnings don't block, but fix them before launch."]
    return "\n".join(lines) + "\n"


def run(run_folder) -> tuple:
    """Returns (markdown, blocking_count). Writes RUN/research/final-review.md."""
    folder = Path(run_folder)
    results = run_checks(folder)
    from .production import name_tool, tool_of
    md = name_tool(report(results), tool_of(folder))
    (folder / "research").mkdir(exist_ok=True)
    (folder / "research" / "final-review.md").write_text(md, encoding="utf-8")
    return md, sum(1 for r in results if not r["ok"] and r["block"])
