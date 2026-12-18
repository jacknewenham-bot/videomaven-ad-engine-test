"""Command line for a WMA run. Use: ./wma <command> ..."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from . import adfit, ads_audit, brief, style, listening, spotcheck, costs, diversity, doctor, activity, cache, comments, dashboard, matrix, dedupe, findings, gallery, handoff, pop, report, scorecard, videoreview, review_final, rules, serve, visual, watch, edit, export, journey, lint, production, review_page, reviews, scoring
from .stages import BY_ID
from .run import GateError, Run

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def money(v: str) -> float:
    """A cost or budget in USD: a real number, zero or more. nan, inf, and negatives are refused."""
    import math
    try:
        x = float(v)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{v!r} isn't an amount. Use a number like 0.04.")
    if math.isnan(x) or math.isinf(x) or x < 0:
        raise argparse.ArgumentTypeError(f"{v!r} isn't an amount. Use zero or more, like 0.04.")
    return x


def count(v: str) -> int:
    try:
        n = int(v)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{v!r} isn't a count. Use a whole number, 0 or more.")
    if n < 0:
        raise argparse.ArgumentTypeError(f"{v!r} isn't a count. Use 0 or more.")
    return n


def starter_files(folder: Path, brand: str) -> list:
    """Copy the files a run starts from into the run folder."""
    copied = []
    for src, dst in [("brand-brief.md", "brand.md"), ("production-profile.json", "production.json")]:
        target = folder / dst
        if not target.exists() and (TEMPLATES / src).exists():
            target.write_text((TEMPLATES / src).read_text(encoding="utf-8").replace("<brand name>", brand), encoding="utf-8")
            copied.append(dst)
    ensure_folders(folder)
    return copied


RUN_FOLDERS = ("research", "proposals", "reviews", "scripts", "decisions", "assets", "footage", "cuts", "visuals")


def ensure_folders(folder) -> None:
    """Every folder a stage asks the person to use exists, including in runs started by an older version."""
    for sub in RUN_FOLDERS:
        (Path(folder) / sub).mkdir(parents=True, exist_ok=True)


def _show_visual(folder, stage_id) -> None:
    """Build the stage's visual page, or say it's missing."""
    out = visual.build(folder, stage_id)
    if out:
        print(f"Visual: {out}")
    else:
        print(f"No visual yet. Write {Path(folder) / 'visuals' / (stage_id + '.json')}, then: ./wma visual {folder} {stage_id}")


def _after_change(folder, page: str = "journey.html", open_page: bool = False) -> None:
    """Rebuild the journey map, keep the page up, and print what's next with the page's link."""
    ensure_folders(folder)
    journey.build(folder)
    if (Path(folder) / "handoff.html").exists():
        handoff.build(folder)  # the hand-off page follows the run to its end
    if (Path(folder) / "reviews" / "cp3.html").exists() and (Path(folder) / "proposals" / "cp3.json").exists():
        review_page.build(folder, "cp3")  # its "say next" line follows the run too
    print("\n")
    url = dashboard.ensure(folder, page, open_page=open_page, say=False)
    print(journey.next_card(Run(folder), url))
    _open_comments(folder)


def _open_comments(folder) -> None:
    """Comments left on the pages come first: Claude acts on them before the next step."""
    from . import comments as cm
    n = len(cm.open_comments(folder))
    if n:
        print(f"\n{n} open comment{'s' if n != 1 else ''} on the pages. Read and act on them first: ./wma comments {folder}")


def _write_or_print(md: str, out: str) -> None:
    if out:
        Path(out).write_text(md, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(md)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="./wma", description="WMA: research, checkpoints, concepts, scripts, and first cuts.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("doctor", help="Check your setup and say what's missing"); s.add_argument("--fix", action="store_true", help="Repair the skill links under .claude/skills")
    s = sub.add_parser("init", help="Start a run for a brand")
    s.add_argument("folder"); s.add_argument("--brand", required=True); s.add_argument("--offer", default=""); s.add_argument("--market", default="", help="Country the ads run in, e.g. MY or US")
    s.add_argument("--test", action="store_true", help="Test mode: dummy data, Claude fills in every answer, nothing is paid for")
    s.add_argument("--decide", choices=("me", "claude"), default="me", help="Who makes the checkpoint decisions. claude: Claude takes its recommendation, labeled as Claude's")
    s.add_argument("--budget", type=money, default=None, help="Approved spend on paid data, in USD. Paid calls past it are refused")
    s = sub.add_parser("next", help="What's next, what happens, and what you need to do"); s.add_argument("folder")
    s = sub.add_parser("status", help="Every stage and its status"); s.add_argument("folder")
    s = sub.add_parser("journey", help="Rebuild the visual journey map"); s.add_argument("folder")
    s = sub.add_parser("done", help="Mark a step done (its output has to exist)"); s.add_argument("folder"); s.add_argument("stage"); s.add_argument("--output", default="")
    s.add_argument("--skip", default="", help="Close it without its output, with the reason it isn't needed this time")
    s = sub.add_parser("review", help="Build the visual decision page for a checkpoint"); s.add_argument("folder"); s.add_argument("checkpoint")
    s = sub.add_parser("decide", help="Record a checkpoint decision, from flags or a decision file")
    s.add_argument("folder"); s.add_argument("checkpoint"); s.add_argument("decision", nargs="?", default="")
    g = s.add_mutually_exclusive_group(); g.add_argument("--approve", action="store_true"); g.add_argument("--reject", action="store_true")
    s.add_argument("--picks", default="", help="Comma-separated option ids, e.g. C1,C4")
    s.add_argument("--reviewer", default=""); s.add_argument("--notes", default="")
    s = sub.add_parser("rules", help="Check concepts and scripts against the meta-ad-concepts and meta-ad-copy rules"); s.add_argument("folder"); s.add_argument("--script", default="")
    s = sub.add_parser("watch", help="Watch a video file: frames, contact sheet, cuts, and audio for transcription"); s.add_argument("video"); s.add_argument("--out", required=True); s.add_argument("--every", type=float, default=1.0); s.add_argument("--source", default="", help="The Ad Library link or post link, for dedupe"); s.add_argument("--force", action="store_true")
    s = sub.add_parser("visual", help="Build the visual summary page for a stage from RUN/visuals/<stage>.json"); s.add_argument("folder"); s.add_argument("stage")
    s = sub.add_parser("budget", help="Set the approved spend on paid data, in USD"); s.add_argument("folder"); s.add_argument("--usd", type=money, required=True)
    s = sub.add_parser("reopen", help="Send a stage back, and every later stage built on it"); s.add_argument("folder"); s.add_argument("stage"); s.add_argument("--dry-run", action="store_true", help="List what would be sent back, change nothing")
    s = sub.add_parser("cost", help="Log a paid data call"); s.add_argument("folder")
    s.add_argument("--provider", required=True); s.add_argument("--tool", required=True); s.add_argument("--usd", type=money, required=True); s.add_argument("--note", default="")
    s = sub.add_parser("audit", help="Audit your own ads from an Ads Manager export"); s.add_argument("csv"); s.add_argument("--min-spend", type=float, default=50.0, help="Smallest spend to judge an ad, in the export's own currency"); s.add_argument("--out", default="")
    s = sub.add_parser("adfit", help="Keep only competitor ads that fit the ICP and niche"); s.add_argument("csv"); s.add_argument("--named", default="", help="File listing the named competitors, one per line"); s.add_argument("--out", default="")
    s = sub.add_parser("spotcheck", help="Sample AI video labels for the reviewer, or score a filled sample")
    s.add_argument("csv"); s.add_argument("--out", default=""); s.add_argument("--n", type=int, default=0); s.add_argument("--seed", type=int, default=0)
    s.add_argument("--score", action="store_true", help="Score a filled spot-check sheet")
    s = sub.add_parser("listen", help="Open social listening: which groups show up around the problem"); s.add_argument("csv"); s.add_argument("--known", default="", help="Comma-separated known ICPs"); s.add_argument("--out", default="")
    s = sub.add_parser("style", help="Check the reference board, or write style.json from the checkpoint 3b picks"); s.add_argument("folder"); s.add_argument("--check", action="store_true", help="Check the board gives a real choice before review")
    s = sub.add_parser("brief", help="Build the single VideoClaw brief from brief.json"); s.add_argument("folder"); s.add_argument("json")
    s = sub.add_parser("themes", help="Group reviews into themes"); s.add_argument("csv"); s.add_argument("--out", default="")
    s.add_argument("--themes", default="", help="JSON file of {theme: [keywords]} for this category"); s.add_argument("--positive", action="store_true", help="Own reviews: keep 4 and 5 stars, find where you win")
    s = sub.add_parser("score", help="Rank angles: a run folder (writes ranking.csv and the scoring page) or an angles CSV"); s.add_argument("csv"); s.add_argument("--top", type=int, default=20); s.add_argument("--explain", action="store_true", help="Show the working behind each score")
    s = sub.add_parser("searched", help="Log a search, scrape, or pull: where, what for, the query, how many results, the link, the cost")
    s.add_argument("folder"); s.add_argument("--source", required=True); s.add_argument("--what", required=True); s.add_argument("--query", default="")
    s.add_argument("--found", type=count, default=0); s.add_argument("--url", default=""); s.add_argument("--usd", type=money, default=0.0)
    s.add_argument("--provider", default=""); s.add_argument("--tool", default=""); s.add_argument("--note", default="")
    s = sub.add_parser("research", help="Build the research activity page: every source, what it turned up, and every search"); s.add_argument("folder")
    s = sub.add_parser("matrix", help="The opportunity matrix: buyer group x awareness with scores and evidence, plus format x hook for the top angles"); s.add_argument("folder")
    s = sub.add_parser("report", help="The research report: ranking, reviews, cells, picks, sources CSVs, and the report and scoring pages"); s.add_argument("folder")
    s = sub.add_parser("scorecard", help="Score each concept on eight criteria before any video is made"); s.add_argument("folder")
    s = sub.add_parser("videoreview", help="Check every structured video review, or print the request for one video"); s.add_argument("folder"); s.add_argument("--prompt", default="", metavar="WATCH_ID")
    s = sub.add_parser("seen", help="Has this source (Ad Library link or ID, post link) been watched already?"); s.add_argument("folder"); s.add_argument("source")
    s = sub.add_parser("cache", help="Look up or save something already paid for, such as an Atria advertiser ID"); s.add_argument("folder"); s.add_argument("kind", nargs="?"); s.add_argument("key", nargs="?"); s.add_argument("value", nargs="?")
    s = sub.add_parser("comments", help="List the comments left on the dashboard pages, reply, or resolve"); s.add_argument("folder"); s.add_argument("--all", action="store_true"); s.add_argument("--reply", default=None, nargs="+", metavar="TEXT"); s.add_argument("--resolve", default=None, metavar="ID"); s.add_argument("--id", default=None)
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
            Run.init(a.folder, a.brand, a.offer, a.market, test=a.test, decide=a.decide, budget=a.budget)
            copied = starter_files(Path(a.folder), a.brand)
            print(f"Run started in {a.folder}. Starter files: {', '.join(copied) or 'none'}")
            print()
            print("What to do now")
            print("  Claude asks the questions and does the work. You answer, and you decide at each checkpoint.")
            print("  Your WMA page shows the map, every stage's page, and each decision. Keep it open; it updates by itself.")
            print()
            _after_change(a.folder, "journey.html", open_page=True)
            if dashboard.running(a.folder):
                print("Check you can see your WMA page. If you can't, click the link or copy it into your browser.")
        elif a.cmd == "next":
            journey.build(a.folder)
            url = dashboard.ensure(a.folder, "journey.html", say=False)
            print(journey.next_card(Run(a.folder), url))
            _open_comments(a.folder)
        elif a.cmd == "status":
            run = Run(a.folder)
            from .production import name_tool, tool_of
            name = lambda t: name_tool(t, tool_of(a.folder))
            phase = None
            for stage, status in run.status():
                if stage.phase != phase:
                    phase = stage.phase
                    print(name(f"\n{phase}"))
                mark = {"done": "[x]", "approved": "[x]", "rejected": "[!]", "pending": "[ ]", "not needed": "[-]"}[status]
                print(name(f"  {mark} {stage.id:16} {stage.name}" + ("  <- you" if stage.you_do else "")))
            print()
            print(journey.next_card(run))
        elif a.cmd == "journey":
            print(f"Open: {journey.build(a.folder)}")
        elif a.cmd == "done":
            _r = Run(a.folder)
            if a.stage in BY_ID and BY_ID[a.stage].kind != "checkpoint" and _r.applies(BY_ID[a.stage]):
                _r._check_gates(a.stage, _r._load())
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
                if not r["videos"] and not a.skip.strip():
                    raise ValueError(f"'{a.stage}' can't close: no videos have been watched. Watch them with ./wma watch, "
                                     "or close it with --skip \"reason\" if this run really has none.")
                if r["videos"]:
                    print(f"Findings: {r['with_findings']} videos, see {r['html']}")
                    gaps = videoreview.missing(a.folder)
                    if gaps:
                        raise ValueError(f"'{a.stage}' can't close: {len(gaps)} video(s) have no complete structured review ({', '.join(gaps[:4])}). "
                                         "Write research/watch/<id>/review.json: six labels with confidence, four scores (./wma videoreview RUN --prompt <id>).")
                    rr = report.build(a.folder)
                    print(f"Report: {rr['reviews']} videos reviewed, {rr['screened']} screened, {rr['duplicates']} duplicates. See {rr['page']}")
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
                elif not _sh.which("vale") and not a.skip.strip():
                    raise ValueError("'lint' can't close: Vale isn't installed, so the writing check can't run. Install it (./setup.sh), "
                                     "or close it with --skip \"reason\" and have the reviewer read every line aloud at checkpoint 4.")
            Run(a.folder).complete(a.stage, a.output, a.skip)
            print(f"Done: {a.stage}")
            if a.stage in ("listening", "primary-research", "ads-audit", "competitors", "reviews", "own-reviews", "plan", "evidence", "rank"):
                print(f"Research activity: {activity.page(a.folder)}")
            _show_visual(a.folder, a.stage)
            if a.stage == "shortlist" and (Path(a.folder) / "concepts.json").exists():
                scorecard.build(a.folder)  # links the shortlist page from the scorecard
            page = f"visuals/{a.stage}.html" if (Path(a.folder) / "visuals" / f"{a.stage}.html").exists() else "journey.html"
            _after_change(a.folder, page)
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
            reset = Run(a.folder).review(a.checkpoint, reviewer, approve, notes, picks)
            if a.checkpoint == "cp3b" and approve and board.exists():
                print(f"Wrote {style.build(a.folder)}")
            (Path(a.folder) / "decisions").mkdir(exist_ok=True)
            (Path(a.folder) / "decisions" / f"{a.checkpoint}.json").write_text(json.dumps(
                {"checkpoint": a.checkpoint, "reviewer": reviewer, "approve": approve, "picks": picks, "notes": notes}, indent=2) + "\n", encoding="utf-8")
            print(f"{a.checkpoint}: {'approved' if approve else 'sent back'}" + (f" · picks: {', '.join(picks)}" if picks else ""))
            if reset:
                print(f"Sent back {len(reset)} stage(s) that depended on it: " + ", ".join(BY_ID[x].name for x in reset))
            _show_visual(a.folder, a.checkpoint)
            if (Path(a.folder) / "proposals" / f"{a.checkpoint}.json").exists():
                review_page.build(a.folder, a.checkpoint)  # the open decision page shows the decision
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
            info = watch.watch(a.video, a.out, a.every, a.source, a.force)
            print(f"Watched {a.video}: {info['seconds']}s, {info['frames']} frames, {len(info['cuts_at_s'])} cuts")
            print(f"  Contact sheet{'s' if len(info['sheets']) > 1 else ''}: {', '.join(str(Path(a.out) / x) for x in info['sheets'])}  ({info['sheet_layout']})")
            print(f"  Audio for transcript: {info['audio'] or 'none'}")
            print(f"  Shots measured: {info['shots']}, one frame each in {Path(a.out) / 'shots'}; fill {Path(a.out) / 'shots.json'} (framing, screen, text, said)")
            print(f"  Findings to fill: {Path(a.out) / 'findings.json'}" if not info["ours"] else "  This is the run's own video: it's compared with the source at checkpoint 5.")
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
            r = Run(a.folder)
            if a.dry_run:
                names = [BY_ID[x].name for x in r.would_reset(a.stage)]
                print(f"Reopening {a.stage} would send back {len(names)} stage(s), because later work was built on it:")
                for n in names:
                    print(f"  - {n}")
                return 0
            reset = r.reopen(a.stage)
            print(f"Reopened {a.stage}. Sent back {len(reset)} stage(s) that were built on it: " + ", ".join(BY_ID[x].name for x in reset))
            _after_change(a.folder)
        elif a.cmd == "budget":
            r = Run(a.folder)
            st = r._load()
            st["budget"] = float(a.usd)
            r._save(st)
            print(f"Approved data budget: ${a.usd:.2f}. Spent so far: ${costs.total(a.folder):.2f}.")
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
            print(f"Spot-check sheet with {len(picked)} random clips: {out}\nThe reviewer marks each 'correct' yes or no, then: ./wma spotcheck {out} --score")
        elif a.cmd == "listen":
            _write_or_print(listening.to_markdown(listening.groups(listening.load(a.csv), [k for k in a.known.split(",") if k.strip()])), a.out)
        elif a.cmd == "brief":
            print(f"VideoClaw brief: {brief.build(a.folder, a.json)}")
        elif a.cmd == "themes":
            tm = json.loads(Path(a.themes).read_text(encoding="utf-8")) if a.themes else (reviews.WIN_THEMES if a.positive else None)
            md = reviews.to_markdown(reviews.themes(reviews.load(a.csv, positive=a.positive), theme_map=tm), positive=a.positive)
            if not a.themes and not a.positive:
                note = ("Note: these use the example themes for video-ad agencies. Write research/complaint-themes.json with this category's own "
                        "themes and keywords, then run this again with --themes research/complaint-themes.json.")
                print(note, file=sys.stderr)
                md = md.replace("\n", f"\n\n> {note}\n", 1)
            _write_or_print(md, a.out)
        elif a.cmd == "score":
            src = Path(a.csv)
            run_folder = src if src.is_dir() else None
            if run_folder:
                src = run_folder / "research" / "angles.csv"
                if not src.exists():
                    raise FileNotFoundError(f"No {src}. Build it at the rank stage (columns in skills/opportunity-research).")
            ranked = scoring.rank_file(src)
            print("Score = demand-weighted opportunity x awareness x desire fit x evidence boost / repeats. Untapped angles rank on demand, value, and fit.")
            print(scoring.OVER_100)
            for i, r in enumerate(ranked[: a.top], 1):
                tags = " ".join(t for t, on in (("[untapped]", r["untapped"]), ("[best for audience]", r["first_for_audience"])) if on)
                print(f"{i:2}. {r['score']:6g}  {r['id']}  {r['audience']} / {r['awareness']} / {r.get('desire', '')}  {r.get('angle', '')} {tags}")
                if a.explain:
                    print(f"      {scoring.line(r)}")
            if run_folder:
                scoring.write_csv(ranked, run_folder / "research" / "ranking.csv")
                (run_folder / "visuals").mkdir(exist_ok=True)
                (run_folder / "visuals" / "rank.json").write_text(json.dumps(scoring.rank_visual(ranked), indent=2) + "\n", encoding="utf-8")
                out = report.scoring_page(run_folder, ranked)
                mx = matrix.page(run_folder)
                journey.build(run_folder)
                print(f"Wrote {run_folder / 'research' / 'ranking.csv'}, {mx}, and {out}")
                dashboard.ensure(run_folder, "visuals/matrix.html", open_page=True)
        elif a.cmd == "searched":
            r = activity.log(a.folder, a.source, a.what, a.query, a.found, a.url, a.usd, a.note, a.provider, a.tool)
            activity.page(a.folder)
            journey.build(a.folder)
            print(f"Logged: {r['source']}, {r['what']}, \"{r['query']}\", {r['found']} found" + (f", ${float(r['usd']):.2f}" if float(r['usd']) else ""))
        elif a.cmd == "research":
            out = activity.page(a.folder)
            print(f"Research activity: {out}")
            dashboard.ensure(a.folder, "visuals/research.html", open_page=True)
        elif a.cmd == "matrix":
            out = matrix.page(a.folder)
            journey.build(a.folder)
            print(f"Opportunity matrix: {out}")
            dashboard.ensure(a.folder, "visuals/matrix.html", open_page=True)
        elif a.cmd == "report":
            r = report.build(a.folder)
            print(f"Report: {r['angles']} angles ranked, {r['reviews']} videos reviewed ({r['screened']} screened), {r['cells']} cells, {r['picks']} concepts, {r['duplicates']} duplicates caught.")
            print(f"  {Path(a.folder) / 'research'}: ranking.csv video-reviews.csv cells.csv picks.csv sources.csv")
            print(f"  Page: {r['page']}")
            dashboard.ensure(a.folder, "visuals/report.html")
        elif a.cmd == "scorecard":
            r = scorecard.build(a.folder)
            for c in r["cards"]:
                weak = [k for k, (v, _) in c["rows"].items() if v < 2]
                print(f"{c['total']:4}  {c['id']}  {c['verdict']}" + (f"  (weak: {', '.join(weak)})" if weak else "") + (f"  [judge: {', '.join(c['missing'])}]" if c["missing"] else ""))
            print(f"Page: {r['page']}")
            dashboard.ensure(a.folder, "visuals/scorecard.html")
        elif a.cmd == "videoreview":
            if a.prompt:
                print(json.dumps(videoreview.request(a.folder, a.prompt), indent=2, ensure_ascii=False))
            else:
                rows = videoreview.load(a.folder)
                out = videoreview.write_csv(a.folder)
                bad = [r for r in rows if r["problems"]]
                print(f"{len(rows)} videos: {sum(1 for r in rows if r['screened'])} screened, {len(rows) - len(bad)} reviewed, {len(bad)} not reviewed or incomplete.")
                for r in bad:
                    print(f"  {r['id']}: {'; '.join(r['problems'])}")
                print(f"Wrote {out}")
        elif a.cmd == "seen":
            w = dedupe.seen(a.folder, a.source)
            print(f"Already watched as {w}. Don't pull or review it again." if w else f"New: {dedupe.canonical(a.source)}")
        elif a.cmd == "cache":
            if a.kind and a.key and a.value is not None:
                cache.put(a.folder, a.kind, a.key, a.value)
                print(f"Saved {a.kind} {a.key} = {a.value}")
            elif a.kind and a.key:
                v = cache.get(a.folder, a.kind, a.key)
                print(v if v is not None else f"Not cached. Look it up once, then: ./wma cache {a.folder} {a.kind} \"{a.key}\" VALUE")
            else:
                print(json.dumps(cache.load(a.folder), indent=2, ensure_ascii=False) or "{}")
        elif a.cmd == "comments":
            words = a.reply or []
            if words and len(words) > 1 and not (a.resolve or a.id):
                a.id, words = words[0], words[1:]  # --reply ID "text" works too
            cid = a.resolve or a.id
            text = " ".join(words)
            if cid:
                comments.reply(a.folder, cid, text, resolve=bool(a.resolve))
                print(f"{'Resolved' if a.resolve else 'Replied to'} {cid}.")
            elif a.reply is not None:
                raise ValueError("Say which comment: --id ID --reply \"text\", or --resolve ID --reply \"text\".")
            else:
                print(comments.text_list(a.folder, a.all))
        elif a.cmd == "production":
            if a.profile:
                prof = production.load(a.profile)
                print(production.name_tool(production.limits_text(prof), production.FILM if production.maker(prof) == "film" else production.tool_name(prof)))
            else:
                key, q = production.MAKER_QUESTION
                print(f"Ask first:\n  {key:20} {q}\n\nIf a tool makes it (VideoClaw, VideoMaven, or another; no filming questions):")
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
                raise FileNotFoundError(f"{a.folder} isn't a run, or the dashboard couldn't start. Try: ./wma serve {a.folder}")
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
            handoff.build(a.folder)
            journey.build(a.folder)
            url = dashboard.ensure(a.folder, "handoff.html", open_page=True, say=False)
            print(journey.next_card(Run(a.folder), url))
    except BrokenPipeError:
        return 0
    except FileNotFoundError as e:
        missing = str(getattr(e, "filename", "") or e)
        hint = ""
        if "/proposals/" in missing.replace("\\", "/"):
            cp = Path(missing).stem
            hint = f" Write it first from templates/proposals/{cp}.json (Claude does this at the checkpoint), then run this again."
        elif missing.endswith("state.json") or "state.json" in missing:
            hint = " That folder isn't a run. Start one with: ./wma init RUN --brand \"Name\""
        if getattr(e, "filename", None):
            print(f"Error: missing file {missing}.{hint}", file=sys.stderr)
        else:  # our own message already says what's missing and what to do
            print(f"Error: {missing}{hint}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"Error: {str(e).strip(chr(39) + chr(34))}", file=sys.stderr)
        return 2
    except (GateError, ValueError, FileExistsError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as e:
        tool = Path(str(e.cmd[0])).name if isinstance(e.cmd, (list, tuple)) and e.cmd else "a tool"
        print(f"Error: {tool} couldn't process the file (exit {e.returncode}). Check it's a real video that plays, then run this again.", file=sys.stderr)
        return 2
    return 0
