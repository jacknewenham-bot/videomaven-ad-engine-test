"""Command line for an ad engine run. Use: python -m engine <command> ..."""

import argparse
import json
import sys
from pathlib import Path

from . import ads_audit, doctor, diversity, export, lint, production, review_page, reviews, scoring
from .run import GateError, Run


TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


def starter_files(folder: Path, brand: str) -> list:
    """Copy the files a run starts from into the run folder."""
    copied = []
    pairs = [("brand-brief.md", "brand.md"), ("production-profile.json", "production.json")]
    for src, dst in pairs:
        target = folder / dst
        if not target.exists() and (TEMPLATES / src).exists():
            text = (TEMPLATES / src).read_text().replace("<brand name>", brand)
            target.write_text(text)
            copied.append(dst)
    for sub in ("research", "proposals", "reviews", "scripts", "decisions"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    return copied


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="engine", description="Ad engine: research, checkpoints, concepts, scripts.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="Start a run for a brand")
    s.add_argument("folder"); s.add_argument("--brand", required=True); s.add_argument("--offer", default=""); s.add_argument("--market", default="US")

    sub.add_parser("doctor", help="Check your setup and say what's missing")

    s = sub.add_parser("status", help="Show every stage and what's next"); s.add_argument("folder")

    s = sub.add_parser("done", help="Mark a step done"); s.add_argument("folder"); s.add_argument("stage"); s.add_argument("--output", default="")

    s = sub.add_parser("review", help="Build the visual decision page for a checkpoint"); s.add_argument("folder"); s.add_argument("checkpoint")

    s = sub.add_parser("decide", help="Record a checkpoint decision from its JSON file"); s.add_argument("folder"); s.add_argument("checkpoint"); s.add_argument("decision")

    s = sub.add_parser("reopen", help="Send a stage back to pending"); s.add_argument("folder"); s.add_argument("stage")

    s = sub.add_parser("score", help="Rank angles from a CSV"); s.add_argument("csv"); s.add_argument("--top", type=int, default=20)

    s = sub.add_parser("diversity", help="Run the diversity test on concepts.json"); s.add_argument("concepts")

    s = sub.add_parser("audit", help="Audit their own ads from an Ads Manager export"); s.add_argument("csv"); s.add_argument("--min-spend", type=float, default=50.0); s.add_argument("--out", default="")

    s = sub.add_parser("production", help="Show the production questions, or the limits for a profile"); s.add_argument("profile", nargs="?", default="")

    s = sub.add_parser("feasible", help="Check concepts against the production profile"); s.add_argument("concepts"); s.add_argument("profile")

    s = sub.add_parser("themes", help="Group negative reviews into complaint themes"); s.add_argument("csv"); s.add_argument("--out", default=""); s.add_argument("--themes", default="", help="JSON file of {theme: [keywords]} for this category"); s.add_argument("--positive", action="store_true", help="Own reviews: keep 4 and 5 stars, find where you win")

    s = sub.add_parser("lint", help="Run Vale on the spoken and written lines of a script"); s.add_argument("brief"); s.add_argument("--config", default=".vale.ini")

    s = sub.add_parser("export", help="Assemble plan.md for the run"); s.add_argument("folder")

    a = p.parse_args(argv)
    try:
        if a.cmd == "doctor":
            return doctor.report()
        if a.cmd == "init":
            Run.init(a.folder, a.brand, a.offer, a.market)
            copied = starter_files(Path(a.folder), a.brand)
            print(f"Run started in {a.folder}. Starter files: {', '.join(copied)}")
            print(f"Next: fill in {a.folder}/brand.md, then ask Claude to run the ad-engine skill for {a.folder}.")
        elif a.cmd == "status":
            run = Run(a.folder)
            for stage, status in run.status():
                print(f"{status:9} {stage.id:16} {stage.name}  [{stage.owner}]")
            nxt = run.next_stage()
            print(f"\nNext: {nxt.name}" + (f" (skill: {nxt.skill})" if nxt and nxt.skill else "") if nxt else "\nRun complete.")
        elif a.cmd == "done":
            Run(a.folder).complete(a.stage, a.output)
            print(f"Done: {a.stage}")
        elif a.cmd == "review":
            out = review_page.build(a.folder, a.checkpoint)
            print(f"Open this in a browser to decide: {out}")
        elif a.cmd == "decide":
            d = json.loads(Path(a.decision).read_text())
            if d.get("checkpoint") not in (None, a.checkpoint):
                raise ValueError(f"That decision file is for {d.get('checkpoint')}, not {a.checkpoint}.")
            Run(a.folder).review(a.checkpoint, d.get("reviewer", ""), bool(d.get("approve")), d.get("notes", ""), d.get("picks", []))
            print(f"{a.checkpoint}: {'approved' if d.get('approve') else 'sent back'}")
        elif a.cmd == "reopen":
            Run(a.folder).reopen(a.stage)
            print(f"Reopened: {a.stage}")
        elif a.cmd == "score":
            for r in scoring.rank_file(a.csv)[: a.top]:
                print(f"{r['score']:6}  {r.get('id', '')}  {r.get('avatar', '')} / {r.get('awareness', '')}  {r.get('angle', '')}")
        elif a.cmd == "diversity":
            print(json.dumps(diversity.check(json.loads(Path(a.concepts).read_text())), indent=2))
        elif a.cmd == "audit":
            md = ads_audit.to_markdown(ads_audit.audit(ads_audit.load(a.csv), a.min_spend))
            if a.out:
                Path(a.out).write_text(md); print(f"Wrote {a.out}")
            else:
                print(md)
        elif a.cmd == "production":
            if a.profile:
                print(production.limits_text(production.load(a.profile)))
            else:
                for key, q in production.QUESTIONS:
                    print(f"{key:20} {q}")
        elif a.cmd == "feasible":
            rows = production.feasible(json.loads(Path(a.concepts).read_text()), production.load(a.profile))
            for r in rows:
                print(f"{'OK     ' if r['ok'] else 'BLOCKED'} {r['id']:6} {r['format']}" + (f"  (needs: {', '.join(r['missing'])})" if r["missing"] else ""))
            return 0 if all(r["ok"] for r in rows) else 1
        elif a.cmd == "themes":
            tm = json.loads(Path(a.themes).read_text()) if a.themes else (reviews.WIN_THEMES if a.positive else None)
            md = reviews.to_markdown(reviews.themes(reviews.load(a.csv, positive=a.positive), theme_map=tm), positive=a.positive)
            if a.out:
                Path(a.out).write_text(md); print(f"Wrote {a.out}")
            else:
                print(md)
        elif a.cmd == "lint":
            alerts = lint.run_vale(a.brief, a.config)
            for x in alerts:
                print(f"line {x['line']}: [{x['severity']}] {x['rule']}: {x['message']}")
            print(json.dumps(lint.summarize(alerts)))
            return 1 if alerts else 0
        elif a.cmd == "export":
            print(f"Wrote {export.build(a.folder)}")
    except (GateError, ValueError, FileNotFoundError, FileExistsError, KeyError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    return 0
