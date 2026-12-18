"""Command line for a WMA run. Use: python -m engine <command> ..."""

import argparse
import json
import os
import sys
from pathlib import Path

from . import adfit, ads_audit, brief, style, listening, spotcheck, costs, diversity, doctor, dashboard, findings, gallery, handoff, pop, review_final, rules, serve, visual, watch, edit, export, journey, lint, production, review_page, reviews, scoring
from .run import GateError, Run

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def starter_files(folder: Path, brand: str) -> list:
    """Copy the files a run starts from into the run folder."""
    copied = []
    for src, dst in [("brand-brief.md", "brand.md"), ("production-profile.json", "production.json")]:
        target = folder / dst
        if not target.exists() and (TEMPLATES / src).exists():
            target.write_text((TEMPLATES / src).read_text(encoding="utf-8").replace("<brand name>", brand), encoding="utf-8")
            copied.append(dst)
    for sub in ("research", "proposals", "reviews", "scripts", "decisions", "footage", "cuts"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    return copied


def _show_visual(folder, stage_id) -> None:
    """Build the stage's visual page, or say it's missing."""
    out = visual.build(folder, stage_id)
    if out:
        print(f"Visual: {out}")
    else:
        print(f"No visual yet. Write {Path(folder) / 'visuals' / (stage_id + '.json')}, then: python -m engine visual {folder} {stage_id}")


def _after_change(folder) -> None:
    """Rebuild the journey map and print what's next."""
    journey.build(folder)
    print("\n")
    print(journey.next_card(Run(folder)))


def _write_or_print(md: str, out: str) -> None:
    if out:
        Path(out).write_text(md, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(md)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="engine", description="WMA: research, checkpoints, concepts, scripts, and first cuts.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("doctor", help="Check your setup and say what's missing"); s.add_argument("--fix", action="store_true", help="Repair the skill links under .claude/skills")
    s = sub.add_parser("init", help="Start a run for a brand")
    s.add_argument("folder"); s.add_argument("--brand", required=True); s.add_argument("--offer", default=""); s.add_argument("--market", default="US")
    s = sub.add_parser("next", help="What's next, what happens, and what you need to do"); s.add_argument("folder")
    s = sub.add_parser("status", help="Every stage and its status"); s.add_argument("folder")
    s = sub.add_parser("journey", help="Rebuild the visual journey map"); s.add_argument("folder")
    s = sub.add_parser("done", help="Mark a step done"); s.add_argument("folder"); s.add_argument("stage"); s.add_argument("--output", default="")
    s = sub.add_parser("review", help="Build the visual decision page for a checkpoint"); s.add_argument("folder"); s.add_argument("checkpoint")
    s = sub.add_parser("decide", help="Record a checkpoint decision, from flags or a decision file")
    s.add_argument("folder"); s.add_argument("checkpoint"); s.add_argument("decision", nargs="?", default="")
    g = s.add_mutually_exclusive_group(); g.add_argument("--approve", action="store_true"); g.add_argument("--reject", action="store_true")
    s.add_argument("--picks", default="", help="Comma-separated option ids, e.g. C1,C4")
    s.add_argument("--reviewer", default=""); s.add_argument("--notes", default="")
    s = sub.add_parser("rules", help="Check concepts and scripts against the meta-ad-concepts and meta-ad-copy rules"); s.add_argument("folder"); s.add_argument("--script", default="")
    s = sub.add_parser("watch", help="Watch a video file: frames, contact sheet, cuts, and audio for transcription"); s.add_argument("video"); s.add_argument("--out", required=True); s.add_argument("--every", type=float, default=1.0)
    s = sub.add_parser("visual", help="Build the visual summary page for a stage from RUN/visuals/<stage>.json"); s.add_argument("folder"); s.add_argument("stage")
    s = sub.add_parser("reopen", help="Send a stage back to pending"); s.add_argument("folder"); s.add_argument("stage")
    s = sub.add_parser("cost", help="Log a paid data call"); s.add_argument("folder")
    s.add_argument("--provider", required=True); s.add_argument("--tool", required=True); s.add_argument("--usd", type=float, required=True); s.add_argument("--note", default="")
    s = sub.add_parser("audit", help="Audit your own ads from an Ads Manager export"); s.add_argument("csv"); s.add_argument("--min-spend", type=float, default=50.0); s.add_argument("--out", default="")
    s = sub.add_parser("adfit", help="Keep only competitor ads that fit the ICP and niche"); s.add_argument("csv"); s.add_argument("--named", default="", help="File listing the named competitors, one per line"); s.add_argument("--out", default="")
    s = sub.add_parser("spotcheck", help="Sample AI video labels for the reviewer, or score a filled sample")
    s.add_argument("csv"); s.add_argument("--out", default=""); s.add_argument("--n", type=int, default=0); s.add_argument("--seed", type=int, default=0)
    s.add_argument("--score", action="store_true", help="Score a filled spot-check sheet")
    s = sub.add_parser("listen", help="Open social listening: which groups show up around the problem"); s.add_argument("csv"); s.add_argument("--known", default="", help="Comma-separated known ICPs"); s.add_argument("--out", default="")
    s = sub.add_parser("style", help="Check the reference board, or write style.json from the checkpoint 3b picks"); s.add_argument("folder"); s.add_argument("--check", action="store_true", help="Check the board gives a real choice before review")
    s = sub.add_parser("brief", help="Build the single VideoClaw brief from brief.json"); s.add_argument("folder"); s.add_argument("json")
    s = sub.add_parser("themes", help="Group reviews into themes"); s.add_argument("csv"); s.add_argument("--out", default="")
    s.add_argument("--themes", default="", help="JSON file of {theme: [keywords]} for this category"); s.add_argument("--positive", action="store_true", help="Own reviews: keep 4 and 5 stars, find where you win")
    s = sub.add_parser("score", help="Rank angles from a CSV"); s.add_argument("csv"); s.add_argument("--top", type=int, default=20); s.add_argument("--explain", action="store_true", help="Show the points behind each score")
    s = sub.add_parser("production", help="Show the production questions, or the limits for a profile"); s.add_argument("profile", nargs="?", default="")
    s = sub.add_parser("feasible", help="Check concepts against the production profile"); s.add_argument("concepts"); s.add_argument("profile")
    s = sub.add_parser("diversity", help="Run the diversity test on concepts.json"); s.add_argument("concepts")
    s = sub.add_parser("lint", help="Run the Vale linters on a script's spoken and written lines"); s.add_argument("brief"); s.add_argument("--config", default=".vale.ini")
    s = sub.add_parser("edit", help="Cut real footage into a captioned 9:16 and 4:5 first cut"); s.add_argument("folder"); s.add_argument("cutlist")
    s = sub.add_parser("open", help="Open the run's dashboard in your browser (starts it if needed), at a page such as reviews/cp3.html"); s.add_argument("folder"); s.add_argument("page", nargs="?", default="journey.html")
    s = sub.add_parser("serve", help="Open the run as a live local web page: click decisions, watch it update"); s.add_argument("folder"); s.add_argument("--port", type=int, default=8765); s.add_argument("--no-open", action="store_true")
    s = sub.add_parser("handoff", help="Build the what-to-do-next page (make the video, tweak the script, or tweak the plan)"); s.add_argument("folder")
    s = sub.add_parser("videos", help="Build the video gallery: every video found and watched, with a player, plus our cuts"); s.add_argument("folder")
    s = sub.add_parser("pop", help="Optional: recommendations to make the video land harder, measured against the references plus Claude's own from RUN/pop.json"); s.add_argument("folder")
    s = sub.add_parser("findings", help="Gather what every watched video taught us: hooks, beats, what to copy, patterns across them"); s.add_argument("folder")
    s = sub.add_parser("final", help="Final review: every skill rule, the four Vale layers, the brief, and production fit, over the finished plan"); s.add_argument("folder")
    s = sub.add_parser("export", help="Assemble plan.md for the run"); s.add_argument("folder")

    a = p.parse_args(argv)
    try:
        if a.cmd == "doctor":
            if a.fix:
                fixed = doctor.fix_skills()
                print("Skills repaired: " + (", ".join(fixed) if fixed else "nothing to fix"))
                msg = doctor.fix_styles()
                if msg:
                    print(msg)
            return doctor.report()
        if a.cmd == "init":
            Run.init(a.folder, a.brand, a.offer, a.market)
            copied = starter_files(Path(a.folder), a.brand)
            print(f"Run started in {a.folder}. Starter files: {', '.join(copied) or 'none'}")
            print()
            print("What to do now")
            print("  Claude asks the questions and does the work. You answer, and you decide at each checkpoint.")
            print("  Your WMA run is open in your browser: the map, every stage's page, and each decision.")
            _after_change(a.folder)
            dashboard.ensure(a.folder, "journey.html", open_page=True)
        elif a.cmd == "next":
            journey.build(a.folder)
            print(journey.next_card(Run(a.folder)))
            dashboard.ensure(a.folder, "journey.html")
        elif a.cmd == "status":
            run = Run(a.folder)
            phase = None
            for stage, status in run.status():
                if stage.phase != phase:
                    phase = stage.phase
                    print(f"\n{phase}")
                mark = {"done": "[x]", "approved": "[x]", "rejected": "[!]", "pending": "[ ]", "not needed": "[-]"}[status]
                print(f"  {mark} {stage.id:16} {stage.name}" + ("  <- you" if stage.you_do else ""))
            print()
            print(journey.next_card(run))
        elif a.cmd == "journey":
            print(f"Open: {journey.build(a.folder)}")
        elif a.cmd == "done":
            if a.stage in ("concepts", "copy"):
                text, blocking = rules.check_run(a.folder, a.stage)
                if blocking:
                    print(text)
                    raise ValueError(f"'{a.stage}' can't close: {blocking} skill rule(s) failing. See {Path(a.folder) / 'research' / 'skill-rules.md'}.")
            if a.stage in ("evidence", "references"):
                r = findings.build(a.folder)
                if r["videos"] and r["incomplete"]:
                    raise ValueError(f"'{a.stage}' can't close: {len(r['incomplete'])} watched video(s) have no findings ({', '.join(r['incomplete'][:4])}). "
                                     "Fill research/watch/<id>/findings.json: hook type and why, beats with times, strongest beat, what to copy. Then run this again.")
                if r["videos"]:
                    print(f"Findings: {r['with_findings']} videos, see {r['html']}")
            if a.stage == "lint":
                import shutil as _sh
                scripts = sorted((Path(a.folder) / "scripts").glob("*.md"))
                if _sh.which("vale") and scripts:
                    failing = {s.name: lint.run_vale(s) for s in scripts}
                    failing = {k: v for k, v in failing.items() if v}
                    if failing:
                        for name, alerts in failing.items():
                            print(f"{name}: {len(alerts)} alert(s)")
                            for x in alerts[:8]:
                                print(f"  line {x['line']}: [{x['severity']}] {x['rule']}: {x['message']}")
                        raise ValueError("'lint' can't close while a script has Vale alerts. Rewrite the flagged lines and run it again.")
                elif not _sh.which("vale"):
                    print("Vale isn't installed, so the writing check didn't run. Closing the stage anyway; install Vale and run 'python -m engine lint' on each script before launch.")
            Run(a.folder).complete(a.stage, a.output)
            print(f"Done: {a.stage}")
            _show_visual(a.folder, a.stage)
            _after_change(a.folder)
            page = f"visuals/{a.stage}.html" if (Path(a.folder) / "visuals" / f"{a.stage}.html").exists() else "journey.html"
            dashboard.ensure(a.folder, page)
        elif a.cmd == "review":
            out = review_page.build(a.folder, a.checkpoint)
            journey.build(a.folder)
            print(f"Decision page: {out}")
            dashboard.ensure(a.folder, f"reviews/{a.checkpoint}.html", open_page=True)
        elif a.cmd == "decide":
            if a.decision:
                d = json.loads(Path(a.decision).read_text(encoding="utf-8"))
                if d.get("checkpoint") not in (None, a.checkpoint):
                    raise ValueError(f"That decision file is for {d.get('checkpoint')}, not {a.checkpoint}.")
                approve, picks, reviewer, notes = bool(d.get("approve")), d.get("picks", []), d.get("reviewer", ""), d.get("notes", "")
            else:
                if not (a.approve or a.reject):
                    raise ValueError("Say --approve or --reject, or pass a decision file.")
                approve, reviewer, notes = a.approve, a.reviewer, a.notes
                picks = [x.strip() for x in a.picks.split(",") if x.strip()]
            board = Path(a.folder) / "proposals" / "cp3b.json"
            if a.checkpoint == "cp3b" and approve and board.exists():
                style.resolve(json.loads(board.read_text(encoding="utf-8")), picks)  # one primary, at most one per element
            Run(a.folder).review(a.checkpoint, reviewer or "unnamed", approve, notes, picks)
            if a.checkpoint == "cp3b" and approve and board.exists():
                print(f"Wrote {style.build(a.folder)}")
            (Path(a.folder) / "decisions").mkdir(exist_ok=True)
            (Path(a.folder) / "decisions" / f"{a.checkpoint}.json").write_text(json.dumps(
                {"checkpoint": a.checkpoint, "reviewer": reviewer, "approve": approve, "picks": picks, "notes": notes}, indent=2) + "\n", encoding="utf-8")
            print(f"{a.checkpoint}: {'approved' if approve else 'sent back'}" + (f" · picks: {', '.join(picks)}" if picks else ""))
            _show_visual(a.folder, a.checkpoint)
            if a.checkpoint == "cp4" and approve:
                print(f"What to do next: {handoff.build(a.folder)}")
            _after_change(a.folder)
        elif a.cmd == "rules":
            if a.script:
                res = rules.check_script(Path(a.script).read_text(encoding="utf-8"), rules.maker_of(a.folder))
                print(rules.report(Path(a.script).stem, res))
                return 1 if rules.summarize(res)["blocking"] else 0
            text, blocking = rules.check_run(a.folder)
            print(text)
            print("All skill rules pass." if not blocking else f"{blocking} rule(s) failing. Fix them, then run this again.")
            return 1 if blocking else 0
        elif a.cmd == "watch":
            info = watch.watch(a.video, a.out, a.every)
            print(f"Watched {a.video}: {info['seconds']}s, {info['frames']} frames, {len(info['cuts_at_s'])} cuts")
            print(f"  Contact sheet: {info['sheet']}  ({info['sheet_layout']})")
            print(f"  Audio for transcript: {info['audio'] or 'none'}")
            print(f"  Shots measured: {info['shots']} in {Path(a.out) / 'shots.json'} (fill framing, screen, text, said)")
            print(f"  Shot log to fill: {Path(a.out) / 'watch.md'}")
        elif a.cmd == "visual":
            out = visual.build(a.folder, a.stage)
            if not out:
                raise ValueError(f"Write {Path(a.folder) / 'visuals' / (a.stage + '.json')} first. See engine/visual.py for the format.")
            journey.build(a.folder)
            print(f"Visual: {out}")
        elif a.cmd == "style":
            if a.check:
                proposal = json.loads((Path(a.folder) / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
                problems = style.check_board(proposal, Path(a.folder))
                primary = sum(1 for o in proposal.get("options", []) if o.get("group") == "primary")
                elements = sorted({o.get("group") for o in proposal.get("options", []) if o.get("group") not in (None, "primary")})
                print(f"Board: {primary} primary styles, element picks for {', '.join(elements) or 'nothing'}.")
                for x in problems:
                    print(f"- {x}")
                print("Ready for review." if not problems else "Fix these before checkpoint 3b.")
                return 1 if problems else 0
            out = style.build(a.folder)
            st = json.loads(out.read_text(encoding="utf-8"))
            print(f"Wrote {out}")
            print(f"Primary style: {st['primary'].get('title')}")
            for e in st["elements"]:
                print(f"  + {e['label']}: {e['title']}")
        elif a.cmd == "reopen":
            Run(a.folder).reopen(a.stage)
            print(f"Reopened: {a.stage}")
            _after_change(a.folder)
        elif a.cmd == "cost":
            total = costs.log(a.folder, a.provider, a.tool, a.usd, a.note)
            journey.build(a.folder)
            print(f"Logged ${a.usd:.4f}. Run total: ${total:.2f}")
        elif a.cmd == "audit":
            _write_or_print(ads_audit.to_markdown(ads_audit.audit(ads_audit.load(a.csv), a.min_spend)), a.out)
        elif a.cmd == "adfit":
            named = [l.strip("-* ").split(",")[0].strip() for l in Path(a.named).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] if a.named else []
            _write_or_print(adfit.to_markdown(adfit.sort(adfit.load(a.csv), named)), a.out)
        elif a.cmd == "spotcheck":
            if a.score:
                r = spotcheck.score(a.csv)
                print(spotcheck.verdict(r))
                return 0 if r["passes"] else 1
            out = a.out or str(Path(a.csv).with_name("spotcheck.csv"))
            picked = spotcheck.sample(a.csv, out, a.n, a.seed)
            print(f"Spot-check sheet with {len(picked)} random clips: {out}\nThe reviewer marks each 'correct' yes or no, then: python -m engine spotcheck {out} --score")
        elif a.cmd == "listen":
            _write_or_print(listening.to_markdown(listening.groups(listening.load(a.csv), [k for k in a.known.split(",") if k.strip()])), a.out)
        elif a.cmd == "brief":
            print(f"VideoClaw brief: {brief.build(a.folder, a.json)}")
        elif a.cmd == "themes":
            tm = json.loads(Path(a.themes).read_text(encoding="utf-8")) if a.themes else (reviews.WIN_THEMES if a.positive else None)
            _write_or_print(reviews.to_markdown(reviews.themes(reviews.load(a.csv, positive=a.positive), theme_map=tm), positive=a.positive), a.out)
        elif a.cmd == "score":
            print(f"Scoring weights: {scoring.STATUS}. Buyer evidence up to 50, complaint match 25, demand up to 25 (only with 2+ buyer mentions).")
            for r in scoring.rank_file(a.csv)[: a.top]:
                print(f"{r['score']:6}  {r.get('id', '')}  {r.get('avatar', '')} / {r.get('awareness', '')}  {r.get('angle', '')}")
                if a.explain:
                    x = scoring.explain(r)
                    print(f"        buyer {x['buyer']} + complaint {x['complaint']} + demand {x['demand']}{'' if x['demand_counted'] else ' (not counted: below buyer bar)'} = {x['points']} x {x['multiplier']}")
        elif a.cmd == "production":
            if a.profile:
                print(production.limits_text(production.load(a.profile)))
            else:
                key, q = production.MAKER_QUESTION
                print(f"Ask first:\n  {key:20} {q}\n\nIf VideoClaw makes it (no filming questions):")
                for key, q in production.VIDEOCLAW_QUESTIONS:
                    print(f"  {key:20} {q}")
                print("\nIf you film it, or both:")
                for key, q in production.QUESTIONS:
                    print(f"  {key:20} {q}")
        elif a.cmd == "feasible":
            rows = production.feasible(json.loads(Path(a.concepts).read_text(encoding="utf-8")), production.load(a.profile))
            for r in rows:
                print(f"{'OK     ' if r['ok'] else 'BLOCKED'} {r['id']:6} {r['format']}" + (f"  (needs: {', '.join(r['missing'])})" if r["missing"] else ""))
            return 0 if all(r["ok"] for r in rows) else 1
        elif a.cmd == "diversity":
            print(json.dumps(diversity.check(json.loads(Path(a.concepts).read_text(encoding="utf-8"))), indent=2))
        elif a.cmd == "lint":
            alerts = lint.run_vale(a.brief, a.config)
            for x in alerts:
                print(f"line {x['line']}: [{x['severity']}] {x['rule']}: {x['message']}")
            print(json.dumps(lint.summarize(alerts)))
            return 1 if alerts else 0
        elif a.cmd == "edit":
            r = edit.build(a.folder, a.cutlist)
            print(f"First cut ready ({r['seconds']}s):\n  9:16  {r['9x16']}\n  4:5   {r['4x5']}\n  captions {r['captions']}")
        elif a.cmd == "open":
            if os.environ.get("ENGINE_NO_DASHBOARD"):
                print("Dashboard is turned off (ENGINE_NO_DASHBOARD).")
            elif not dashboard.ensure(a.folder, a.page, open_page=True):
                raise FileNotFoundError(f"{a.folder} isn't a run, or the dashboard couldn't start. Try: python -m engine serve {a.folder}")
        elif a.cmd == "serve":
            serve.serve(a.folder, a.port, not a.no_open)
        elif a.cmd == "handoff":
            print(f"Hand-off page: {handoff.build(a.folder)}")
        elif a.cmd == "findings":
            r = findings.build(a.folder)
            print(f"Findings: {r['with_findings']} of {r['videos']} watched videos. {r['md']} and {r['html']}")
            if r["incomplete"]:
                print("No findings yet for: " + ", ".join(r["incomplete"]) + ". Fill research/watch/<id>/findings.json for each.")
        elif a.cmd == "videos":
            print(f"Video gallery: {gallery.build(a.folder)}")
        elif a.cmd == "pop":
            r = pop.build(a.folder)
            print(f"Make it pop: {r['own']} from the analysis, {r['measured']} measured, {r['ok']} already right. {r['md']} and {r['html']}")
            handoff.build(a.folder)
            dashboard.ensure(a.folder, "visuals/pop.html", open_page=True)
        elif a.cmd == "final":
            md, blocking = review_final.run(a.folder)
            print(md)
            return 1 if blocking else 0
        elif a.cmd == "export":
            md, blocking = review_final.run(a.folder)
            print(md)
            if blocking:
                raise ValueError(f"Not exported: {blocking} final-review check(s) failing. Fix them, then run export again. Details: {Path(a.folder) / 'research' / 'final-review.md'}")
            print(f"Wrote {export.build(a.folder)}")
            if (Path(a.folder) / "handoff.html").exists():
                dashboard.ensure(a.folder, "handoff.html", open_page=True)
    except BrokenPipeError:
        return 0
    except FileNotFoundError as e:
        missing = str(getattr(e, "filename", "") or e)
        hint = ""
        if "/proposals/" in missing.replace("\\", "/"):
            cp = Path(missing).stem
            hint = f" Write it first from templates/proposals/{cp}.json (Claude does this at the checkpoint), then run this again."
        elif missing.endswith("state.json") or "state.json" in missing:
            hint = " That folder isn't a run. Start one with: python -m engine init RUN --brand \"Name\""
        print(f"Error: missing file {missing}.{hint}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"Error: {str(e).strip(chr(39) + chr(34))}", file=sys.stderr)
        return 2
    except (GateError, ValueError, FileExistsError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    return 0
