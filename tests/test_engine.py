import html
import csv
import json
import re
import math
import os
import subprocess
import shutil
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import diversity, export, lint, review_page, reviews, scoring  # noqa: E402
from engine.cli import main

os.environ["ENGINE_NO_DASHBOARD"] = "1"  # tests never start a background dashboard
os.environ["ENGINE_NO_BROWSER"] = "1"  # noqa: E402
from engine.run import GateError, Run  # noqa: E402
from engine.stages import STAGES  # noqa: E402

SAMPLE = ROOT / "examples" / "sample"


def _proposals(folder):
    """Every checkpoint gets the sample proposal, so decisions have real options to pick from."""
    import shutil
    (Path(folder) / "proposals").mkdir(parents=True, exist_ok=True)
    for f in (SAMPLE / "proposals").glob("*.json"):
        if not (Path(folder) / "proposals" / f.name).exists():
            shutil.copy(f, Path(folder) / "proposals" / f.name)


def _picks(folder, cp):
    """The recommended options, topped up to each group's minimum: a valid approval for any sample checkpoint."""
    prop = json.loads((Path(folder) / "proposals" / f"{cp}.json").read_text(encoding="utf-8"))
    opts = prop.get("options", [])
    groups = prop.get("groups") or [{"id": None, **(prop.get("pick") or {})}]
    out = []
    for g in groups:
        mine = [o for o in opts if g.get("id") is None or o.get("group") == g.get("id")]
        chosen = [o["id"] for o in mine if o.get("recommended")]
        mx = g.get("max")
        chosen = chosen[: int(mx)] if mx is not None else chosen
        for o in mine:
            if len(chosen) >= int(g.get("min", 0) or 0):
                break
            if o["id"] not in chosen:
                chosen.append(o["id"])
        out += chosen
    return out


def _finish_until(run, stop_id):
    _proposals(run.folder)
    for s in STAGES:
        if s.id == stop_id:
            return
        if not run.applies(s):
            continue
        if s.kind == "checkpoint":
            run.review(s.id, "tester", True, "looks right", _picks(run.folder, s.id))
        else:
            run.complete(s.id, skip="test")


def test_gate_blocks_work_past_unapproved_checkpoint(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    _finish_until(run, "cp1")
    with pytest.raises(GateError):
        run.complete("plan", skip="test")
    run.review("cp1", "founder", True, "avatars match the calls", _picks(run.folder, "cp1"))
    run.complete("plan", skip="test")


def test_review_needs_a_reason_and_finished_steps(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    with pytest.raises(GateError):
        run.review("cp1", "founder", True, "too early")
    _finish_until(run, "cp1")
    with pytest.raises(ValueError):
        run.review("cp1", "founder", True, "  ")


def test_rejected_checkpoint_keeps_blocking_and_logs(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    _finish_until(run, "cp1")
    run.review("cp1", "founder", False, "wrong avatar")
    with pytest.raises(GateError):
        run.complete("plan", skip="test")
    log = (tmp_path / "r" / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(log[0])["decision"] == "rejected"


def test_full_run_completes_and_exports(tmp_path):
    run = Run.init(tmp_path / "r", "Brand", "Offer")
    _finish_until(run, None)
    assert run.next_stage() is None
    plan = export.build(tmp_path / "r").read_text(encoding="utf-8")
    assert "# Ad plan: Brand" in plan and "Checkpoint 3" in plan


def test_scoring_favors_buyer_evidence():
    base = {"id": "a", "avatar": "x", "awareness": "problem", "value": 4, "confidence": 0.7, "demand": 50, "buyer_mentions": 0, "complaint_match": 0}
    assert scoring.score_angle(base) > 0  # no buyers still scores
    with_buyers = dict(base, id="b", buyer_mentions=5, complaint_match=1)
    ranked = scoring.rank([base, with_buyers])
    assert ranked[0]["id"] == "b"
    with pytest.raises(ValueError):
        scoring.score_angle(dict(base, awareness="curious"))


def test_sample_angles_rank():
    ranked = scoring.rank_file(SAMPLE / "research" / "angles.csv")
    assert ranked[0]["id"] == "A1"
    # the untapped angle from social listening ranks in the top three with zero buyer mentions
    a7 = next(r for r in ranked if r["id"] == "A7")
    assert a7["untapped"] and a7["buyer_mentions"] == 0 and ranked.index(a7) < 3


def test_scoring_formula_steps():
    rows = [
        {"id": "a", "audience": "big", "awareness": "problem", "desire": "d", "value": 5, "confidence": 1, "google_volume": 10000, "reddit_score": 100},
        {"id": "b", "audience": "small", "awareness": "problem", "desire": "d", "value": 5, "confidence": 1, "google_volume": 100, "reddit_score": 0},
    ]
    r = {x["id"]: x for x in scoring.rank(rows)}
    assert r["a"]["demand"] == 100 and r["a"]["opportunity"] == 100.0 and r["a"]["score"] == 100.0
    assert r["b"]["demand"] == round(70 * math.log1p(100) / math.log1p(10000))
    # competition: three or more advertisers takes 6% off
    assert scoring.explain(dict(rows[0], advertisers=3), scoring.demand_by_audience(rows))["competition"] == 0.94
    # awareness and desire fit multiply; boost tops out at 1.5; repeats divide
    x = scoring.explain(dict(rows[0], awareness="most", desire_fit=0.5, buyer_mentions=9, complaint_match=1, prior=1), scoring.demand_by_audience(rows))
    assert x["awareness_w"] == 0.36 and x["boost"] == 1.5 and x["score"] == round(100 * 0.36 * 0.5 * 1.5 / 2, 1)
    # no buyer mentions is never a penalty
    assert scoring.explain(rows[0], scoring.demand_by_audience(rows))["boost"] == 1.0
    with pytest.raises(ValueError):
        scoring.explain(dict(rows[0], desire_fit=2))


def test_diversity_flags_variation_and_gaps():
    concepts = json.loads((SAMPLE / "concepts.json").read_text(encoding="utf-8"))
    assert diversity.check(concepts)["passes"]
    copy = dict(concepts[0], id="C6", format="Static")  # same avatar, desire, awareness, messenger, visual
    result = diversity.check(concepts + [copy])
    assert result["variations"] == [{"id": "C6", "same_as": "C1"}]
    assert result["counts"]["concepts"] == 5


def test_review_themes():
    rows = reviews.load(SAMPLE / "research" / "reviews.csv")
    assert len(rows) == 7  # the five-star review is dropped
    themes = {t["theme"]: t["count"] for t in reviews.themes(rows)}
    assert themes["slow turnaround"] >= 2
    assert "Where competitors lose" in reviews.to_markdown(reviews.themes(rows))


def test_lint_extracts_only_spoken_and_ad_copy():
    text = (SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8")
    lines = [t for _, t in lint.extract(text)]
    assert "You spent $700 on a machine and put two-month-old beans in it." in lines
    assert "Check your roast date" in lines
    assert "First bag free" in lines  # headline
    assert not any("Roaster holds a grocery bag" in t for t in lines)  # visual column skipped
    assert not any("What happens to beans" in t for t in lines)  # founder questions skipped


def test_parse_vale_json_maps_back_to_source_lines():
    mapping = [(10, "first"), (14, "second")]
    raw = json.dumps({"tmp.md": [{"Line": 2, "Check": "ai-tells.Dash", "Severity": "error", "Message": "No dashes.", "Match": "-"}]})
    alerts = lint.parse_vale_json(raw, mapping)
    assert alerts[0]["line"] == 14
    assert lint.summarize(alerts)["by_package"] == {"ai-tells": 1}


def test_review_page_renders_recommendations_and_escapes(tmp_path):
    proposal = json.loads((SAMPLE / "proposals" / "cp3.json").read_text(encoding="utf-8"))
    proposal["options"][0]["title"] = "<script>alert(1)</script>"
    html = review_page.render(proposal)
    assert "Recommended" in html and "<script>alert(1)</script>" not in html.split('id="proposal"')[0]
    assert html.count("' checked>") == 1  # one concept recommended


def test_cli_review_and_decide(tmp_path, capsys):
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "cp3")
    (folder / "proposals").mkdir(exist_ok=True)
    (folder / "proposals" / "cp3.json").write_text((SAMPLE / "proposals" / "cp3.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["review", str(folder), "cp3"]) == 0
    assert (folder / "reviews" / "cp3.html").exists()
    decision = tmp_path / "d.json"
    decision.write_text(json.dumps({"checkpoint": "cp3", "reviewer": "J", "approve": True, "picks": ["C1", "C4"], "notes": "strongest proof"}), encoding="utf-8")
    assert main(["decide", str(folder), "cp3", str(decision)]) != 0  # checkpoint 3 picks one concept
    decision.write_text(json.dumps({"checkpoint": "cp3", "reviewer": "J", "approve": True, "picks": ["C1"], "notes": "strongest proof"}), encoding="utf-8")
    assert main(["decide", str(folder), "cp3", str(decision)]) == 0
    assert json.loads((folder / "state.json").read_text(encoding="utf-8"))["stages"]["cp3"]["picks"] == ["C1"]
    assert (folder / "visuals" / "cp3.html").exists()  # checkpoints get a visual automatically


def test_production_profile_blocks_unproducible_formats():
    from engine import production
    concepts = json.loads((SAMPLE / "concepts.json").read_text(encoding="utf-8"))
    no_people = {"on_camera": {"available": False}, "human_voiceover": {"available": False}, "statics_ok": True, "screenshots": True}
    rows = {r["id"]: r for r in production.feasible(concepts, no_people)}
    assert not rows["C2"]["ok"] and "on_camera" in rows["C2"]["missing"]
    assert rows["C3"]["ok"]  # carousel static
    sample = production.load(SAMPLE / "production.json")
    assert all(r["ok"] for r in production.feasible(concepts, sample))
    text = production.limits_text(no_people)
    assert "No one on camera" in text and "No voice" in text


def test_production_is_asked_at_kickoff():
    ids = [s.id for s in STAGES]
    assert ids.index("kickoff") < ids.index("production") < ids.index("primary-research")


def test_ads_audit_scores_winners_and_losers():
    from engine import ads_audit
    result = ads_audit.audit(ads_audit.load(SAMPLE / "research" / "ads-export.csv"))
    verdicts = {a["ad_name"]: a["verdict"] for a in result["ads"]}
    assert verdicts["Roaster demo v1"] == "winner"
    assert verdicts["Latte habit UGC"] == "loser"
    assert verdicts["Gift box teaser"] == "too little spend"
    v1 = next(a for a in result["ads"] if a["ad_name"] == "Roaster demo v1")
    assert v1["hook_rate"] == 0.28 and v1["hold_rate"] == 0.3
    assert "Own ads audit" in ads_audit.to_markdown(result)


def test_themes_match_whole_words_only():
    rows = [{"competitor": "X", "rating": "1", "text": "Delivery was late again and I waited."}]
    names = [t["theme"] for t in reviews.themes(rows)]
    assert "looks or sounds AI" not in names and "slow turnaround" in names


def test_own_reviews_find_where_we_win():
    rows = reviews.load(SAMPLE / "research" / "own-reviews.csv", positive=True)
    assert len(rows) == 4  # the two-star review is dropped
    themes = {t["theme"]: t["count"] for t in reviews.themes(rows, theme_map=reviews.WIN_THEMES)}
    assert themes["fast turnaround"] >= 2 and "easy to work with" in themes
    assert "Where we win" in reviews.to_markdown(reviews.themes(rows, theme_map=reviews.WIN_THEMES), positive=True)


def test_review_stages_in_order():
    ids = [s.id for s in STAGES]
    assert ids.index("competitors") < ids.index("reviews") < ids.index("own-reviews") < ids.index("building-blocks")


def test_doctor_reports_and_init_creates_starter_files(tmp_path, capsys):
    from engine import doctor
    statuses = {item: status for status, item, _ in doctor.checks()}
    assert statuses["Python 3.10+"] == "ok"
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "Acme"]) == 0
    assert "Acme" in (folder / "brand.md").read_text(encoding="utf-8")
    assert (folder / "production.json").exists() and (folder / "proposals").is_dir()


def test_every_checkpoint_has_a_renderable_starter_proposal():
    for cp in ("cp1", "cp2", "cp3", "cp3b", "cp4", "cp5", "cp6"):
        proposal = json.loads((ROOT / "templates" / "proposals" / f"{cp}.json").read_text(encoding="utf-8"))
        assert proposal["checkpoint"] == cp
        assert "Recommended" in review_page.render(proposal)



def test_every_stage_explains_itself():
    for s in STAGES:
        assert s.phase and s.what, s.id
        if s.kind in ("input", "checkpoint"):
            assert s.you_do, f"{s.id} needs a 'you_do'"


def test_journey_map_and_next_card(tmp_path):
    from engine import journey
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "Acme"]) == 0
    page = (folder / "journey.html").read_text(encoding="utf-8")
    assert "Kickoff interview" in page and "Waiting for you" not in page and 'class="step is-now"' in page and ">You<" in page
    assert 'id="choose-what-to-test"' in page and "Previous phase" in page
    card = journey.next_card(Run(folder))
    lines = card.splitlines()
    assert lines[0].startswith("---") and lines[1].startswith("NEXT STEP") and lines[-1].startswith("---")
    assert "What you do:" in card and 'say "next" to continue' in card


def test_decide_with_flags_and_cost_log(tmp_path):
    folder = tmp_path / "r"
    main(["init", str(folder), "--brand", "Acme"])
    _finish_until(Run(folder), "cp1")
    assert main(["decide", str(folder), "cp1", "--approve", "--picks", "A1,A2", "--reviewer", "J", "--notes", "matches calls"]) == 0
    st = json.loads((folder / "state.json").read_text(encoding="utf-8"))["stages"]["cp1"]
    assert st["status"] == "approved" and st["picks"] == ["A1", "A2"]
    assert main(["decide", str(folder), "cp2"]) == 2  # neither --approve nor --reject
    assert main(["cost", str(folder), "--provider", "treg", "--tool", "kw", "--usd", "0.05"]) == 0
    from engine import costs
    assert costs.total(folder) == 0.05


def test_prior_concepts_lower_the_score():
    base = {"id": "a", "avatar": "x", "awareness": "problem", "value": 4, "confidence": 0.7, "demand": 50, "buyer_mentions": 3}
    assert scoring.score_angle(dict(base, prior=1)) < scoring.score_angle(base)


def test_edit_builds_both_formats(tmp_path):
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    from engine import edit
    (tmp_path / "footage").mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30", "-t", "2", str(tmp_path / "footage" / "a.mp4")], check=True)
    cut = tmp_path / "cut.json"
    cut.write_text(json.dumps({"concept": "C9", "clips": [{"file": "footage/a.mp4", "in": 0, "out": 1.5, "caption": "Hello"}]}), encoding="utf-8")
    out = edit.build(tmp_path, cut)
    for key in ("9x16", "4x5"):
        assert Path(out[key]).exists()
    assert "Hello" in Path(out["captions"]).read_text(encoding="utf-8")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"clips": [{"file": "footage/missing.mp4", "in": 1, "out": 0}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        edit.build(tmp_path, bad)


def test_every_skill_is_linked_for_claude_code():
    for skill in (ROOT / "skills").iterdir():
        assert (ROOT / ".claude" / "skills" / skill.name / "SKILL.md").exists(), skill.name


def test_adfit_keeps_only_icp_and_niche_matches():
    from engine import adfit
    result = adfit.sort(adfit.load(SAMPLE / "research" / "competitor-ads.csv"), ["Brand A", "Brand B", "Brand C"])
    assert [a["id"] for a in result["kept"]] == ["M1", "M3"]
    assert [a["id"] for a in result["dropped"]] == ["M2", "M4"]
    assert [a["id"] for a in result["unlabeled"]] == ["M5"]
    assert result["named_kept"] == 2
    assert "Label these before checkpoint 2: M5" in adfit.to_markdown(result)



def test_listening_surfaces_new_groups():
    from engine import listening
    rows = listening.groups(listening.load(SAMPLE / "research" / "listening.csv"), ["home espresso owner", "remote worker"])
    new = {r["group"] for r in rows if not r["known"]}
    assert new == {"office manager", "new parent"}
    assert "New groups worth a look" in listening.to_markdown(rows)


def test_listening_comes_first_and_choose_section_sits_between_rank_and_scripts():
    ids = [s.id for s in STAGES]
    assert ids.index("production") < ids.index("listening") < ids.index("primary-research") < ids.index("building-blocks")
    assert ids.index("concepts") < ids.index("shortlist") < ids.index("cp3") < ids.index("references") < ids.index("cp3b") < ids.index("brief") < ids.index("assets")


def test_videoclaw_brief_has_one_of_everything(tmp_path):
    from engine import brief, style
    board = json.loads((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
    picked = style.resolve(board, ["S1", "H1", "CA1"])
    (tmp_path / "style.json").write_text(json.dumps(picked), encoding="utf-8")
    good = dict(json.loads((SAMPLE / "brief.json").read_text(encoding="utf-8")), style=picked)
    out = brief.build(tmp_path, SAMPLE / "brief.json").read_text(encoding="utf-8")
    for part in ("1. The video concept", "2. The video to copy", "shot for shot", "Remake map", "ROASTED YESTERDAY?", "Hook style", "3. Script wording", "4. Skill to apply", "Offer:"):
        assert part in out
    bad = dict(good, skill="anything", style=dict(picked, primary=[picked["primary"], picked["primary"]]))
    assert brief.validate(bad)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError):
        brief.build(tmp_path, path)


def test_spotcheck_samples_and_scores(tmp_path):
    import csv
    from engine import spotcheck
    sheet = tmp_path / "sc.csv"
    picked = spotcheck.sample(SAMPLE / "research" / "video-labels.csv", sheet, seed=3)
    assert len(picked) == 10
    rows = list(csv.DictReader(sheet.open(encoding="utf-8")))
    for i, r in enumerate(rows):
        r["correct"] = "yes" if i < 8 else "no"
    with sheet.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    result = spotcheck.score(sheet)
    assert result["accuracy"] == 0.8 and not result["passes"]
    assert "needs work before you scale" in spotcheck.verdict(result)


def test_demand_counts_without_buyer_evidence():
    """Untapped angles: search and Reddit demand count even with no buyer mentions, capped at a 30% lift."""
    base = {"id": "a", "avatar": "x", "awareness": "problem", "value": 5, "confidence": 1, "demand": 100, "buyer_mentions": 0}
    none = dict(base, demand=0)
    assert scoring.score_angle(base) == 100.0 and scoring.score_angle(none) == 70.0
    assert scoring.explain(base)["untapped"]


def test_reference_board_gives_a_real_choice_and_one_primary():
    from engine import style
    board = json.loads((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
    assert style.check_board(board) == []
    assert style.check_board(json.loads((ROOT / "templates" / "proposals" / "cp3b.json").read_text(encoding="utf-8")))  # starter is too thin on purpose
    with pytest.raises(ValueError):
        style.resolve(board, ["H1"])  # no primary
    with pytest.raises(ValueError):
        style.resolve(board, ["S1", "S2"])  # two primaries
    with pytest.raises(ValueError):
        style.resolve(board, ["S1", "H1", "H2"])  # two hooks
    picked = style.resolve(board, ["S1", "H1"])
    assert picked["primary"]["id"] == "S1" and len(picked["primary"]["sources"]) == 1 and len(picked["primary"]["shots"]) == 4
    with pytest.raises(ValueError):
        style.resolve(board, ["S1", "H1", "CA1", "SO1"])  # three borrows: too far from the source
    blended = json.loads(json.dumps(board))
    blended["options"][0]["sources"].append("https://example.com/v99")
    assert any("exactly one source video" in x for x in style.check_board(blended))
    unwatched = json.loads(json.dumps(board))
    unwatched["options"][0]["shots"] = []
    assert any("shot list" in x for x in style.check_board(unwatched))
    assert picked["elements"][0]["element"] == "hook"


def test_grouped_decision_page_has_one_table_per_group():
    board = json.loads((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
    html = review_page.render(board)
    assert "Primary style" in html and "Pick one" in html and "Optional. Pick one at most" in html
    assert html.count("data-group='primary'") == sum(1 for o in board["options"] if o["group"] == "primary")
    assert "Our recommendation" in html and "Paste this in the chat" in html


def test_cli_style_pick_writes_style_json(tmp_path):
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "cp3b")
    (folder / "proposals" / "cp3b.json").write_text((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["style", str(folder), "--check"]) != 0  # nothing watched yet: no primary can play on the page
    for d in (SAMPLE / "watch").iterdir():
        (folder / "research" / "watch" / d.name).mkdir(parents=True)
        for f in d.iterdir():
            (folder / "research" / "watch" / d.name / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        (folder / "research" / "watch" / d.name / "sheet.jpg").write_bytes(b"")
    assert main(["style", str(folder), "--check"]) == 0
    assert main(["decide", str(folder), "cp3b", "--approve", "--picks", "S1,S2", "--reviewer", "J", "--notes", "x"]) != 0
    assert main(["decide", str(folder), "cp3b", "--approve", "--picks", "S1,H1", "--reviewer", "J", "--notes", "closest to what we can film"]) == 0
    assert json.loads((folder / "style.json").read_text(encoding="utf-8"))["primary"]["id"] == "S1"


def test_every_stage_can_have_a_visual(tmp_path):
    from engine import visual
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    (folder / "visuals").mkdir(exist_ok=True)
    data = {"headline": "Stale beans is the top complaint", "flow": [{"label": "Went in", "items": ["412 reviews"]},
            {"label": "What happened", "items": ["Grouped"]}, {"label": "Came out", "items": ["6 themes"]}],
            "stats": [{"label": "Reviews", "value": 412}], "chart": {"title": "Themes", "bars": [{"label": "Stale", "value": 88, "highlight": True}]},
            "choices": [{"choice": "Lead with stale", "why": "Most mentions", "instead_of": "Price"}],
            "media": [{"url": "javascript:alert(1)", "caption": "x"}]}
    for s in STAGES:
        if s.kind != "checkpoint":
            (folder / "visuals" / f"{s.id}.json").write_text(json.dumps(data), encoding="utf-8")
            page = visual.render(s.id, data, "B")
            assert html.escape(s.name, quote=True) in page and "Choices made" in page and "javascript:" not in page
    assert main(["done", str(folder), "kickoff", "--skip", "test"]) == 0
    assert (folder / "visuals" / "kickoff.html").exists()
    assert 'href="visuals/kickoff.html"' in (folder / "journey.html").read_text(encoding="utf-8")


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="needs ffmpeg")
def test_watch_extracts_frames_sheet_cuts_and_audio(tmp_path):
    import subprocess
    from engine import watch
    video = tmp_path / "ad.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30", "-f", "lavfi", "-i",
                    "smptebars=size=320x180:rate=30", "-f", "lavfi", "-i", "sine=frequency=330", "-filter_complex",
                    "[0:v]trim=0:3,setpts=PTS-STARTPTS[a];[1:v]trim=0:3,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]",
                    "-map", "[v]", "-map", "2:a", "-t", "6", str(video)], check=True)
    info = watch.watch(video, tmp_path / "w")
    assert info["frames"] >= 5 and (tmp_path / "w" / "sheet.jpg").exists()
    assert any(2.5 <= t <= 3.5 for t in info["cuts_at_s"])
    assert (tmp_path / "w" / "audio.wav").exists()
    assert "shots.json" in (tmp_path / "w" / "watch.md").read_text(encoding="utf-8")
    shots = json.loads((tmp_path / "w" / "shots.json").read_text(encoding="utf-8"))
    assert all((tmp_path / "w" / sh["frame"]).exists() for sh in shots)  # a frame from every shot, however short
    assert info["ours"] is False
    shots = json.loads((tmp_path / "w" / "shots.json").read_text(encoding="utf-8"))
    assert len(shots) == 2 and abs(shots[1]["at"] - 3.0) < 0.5


def test_no_skill_asks_the_user_to_describe_a_video():
    text = (ROOT / "skills" / "watch-video" / "SKILL.md").read_text(encoding="utf-8")
    assert "Never ask the user to describe" in text or "never ask the user to explain or describe" in text.lower()
    assert "watch-video" in (ROOT / "skills" / "own-ads-audit" / "SKILL.md").read_text(encoding="utf-8")
    assert "Never ask the user to describe a video" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")


def test_videoclaw_mode_never_asks_to_film(tmp_path):
    from engine import production
    run = Run.init(tmp_path / "r", "Brand")
    (tmp_path / "r" / "production.json").write_text(json.dumps({"maker": "videoclaw", "existing_footage": ["logo"]}), encoding="utf-8")
    ids = [s.id for s, st in run.status() if st != "not needed"]
    assert "record" not in ids and "edit" not in ids and "assets" not in ids
    assert "brand-assets" in ids and "videoclaw" in ids
    for s, st in run.status():
        if st != "not needed" and s.you_do:
            text = s.you_do.lower().replace("nothing to film", "")
            assert not re.search(r"\b(film|shoot|record)\b", text) and "you'll record" not in text, s.id
    with pytest.raises(ValueError):
        run.complete("record", skip="test")
    _finish_until(run, None)
    assert run.next_stage() is None
    keys = [k for k, _ in production.questions_for({"maker": "videoclaw"})]
    assert "on_camera" not in keys and "filming_days" not in keys
    assert "Never ask them to shoot" in production.limits_text({"maker": "videoclaw"})
    from engine import journey
    journey.build(tmp_path / "r")
    assert "Not needed, because VideoClaw makes the video" in (tmp_path / "r" / "journey.html").read_text(encoding="utf-8")


def test_film_mode_keeps_recording(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    (tmp_path / "r" / "production.json").write_text(json.dumps({"maker": "film"}), encoding="utf-8")
    ids = [s.id for s, st in run.status() if st != "not needed"]
    assert "record" in ids and "edit" in ids and "videoclaw" not in ids


def test_brief_remake_needs_one_row_per_source_shot(tmp_path):
    from engine import brief, style
    board = json.loads((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8"))
    good = dict(json.loads((SAMPLE / "brief.json").read_text(encoding="utf-8")), style=style.resolve(board, ["S1"]))
    assert brief.validate(good) == []
    drift = dict(good, script=dict(good["script"], hook="A hook that isn't in any shot"))
    assert any("word for word" in x for x in brief.validate(drift))
    short = dict(good, remake=good["remake"][:2])
    assert any("one row per source shot" in x for x in brief.validate(short))
    md = brief.to_markdown(dict(good, maker="videoclaw"))
    assert "Nothing is filmed or recorded" in md and "0.0s to 1.5s" in md


def test_skill_rules_pass_on_the_sample_and_catch_drift():
    from engine import rules
    concepts = json.loads((SAMPLE / "concepts.json").read_text(encoding="utf-8"))
    assert not rules.summarize(rules.check_concepts(concepts))["blocking"]
    script = (SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8")
    assert not rules.summarize(rules.check_script(script, "videoclaw"))["blocking"]
    # Drift the skills forbid
    bad = dict(concepts[0], source="", variations=[], destination="Checkout")
    fails = {r["rule"] for r in rules.check_concept(bad) if not r["ok"]}
    assert any("matrix column" in f for f in fails) and any("education step" in f for f in fails) and any("variations" in f for f in fails)
    drift = script.replace("1. When was your coffee roasted?", "1. Hi, I'm Sam, the founder of Harbor Roast, and today I want to tell you our story")
    drift = drift.replace("| Hook |", "| Proof |", 1).replace("Rated 4.8", "Rated 4.8 \u2014 trusted")
    drift = drift.replace("2. Roasted yesterday, shipped today", "2. Roasted yesterday and shipped to your door the very next day")
    fails = {r["rule"] for r in rules.check_script(drift, "videoclaw") if not r["ok"] and r["block"]}
    assert any("introduces" in f for f in fails), fails
    assert any("two seconds" in f for f in fails)
    assert any("order" in f for f in fails)
    assert any("40 characters" in f for f in fails)
    assert any("em dash" in f for f in fails)
    filming = script + "\n- Film the founder at the roastery\n"
    assert any("No filming asks" in r["rule"] and not r["ok"] for r in rules.check_script(filming, "videoclaw"))


def test_done_refuses_concepts_and_copy_that_break_the_skills(tmp_path):
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "concepts")
    bad = json.loads((SAMPLE / "concepts.json").read_text(encoding="utf-8"))
    for c in bad:
        c["source"] = ""
    (folder / "concepts.json").write_text(json.dumps(bad), encoding="utf-8")
    assert main(["done", str(folder), "concepts", "--skip", "test"]) != 0
    (folder / "concepts.json").write_text((SAMPLE / "concepts.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["done", str(folder), "concepts", "--skip", "test"]) == 0
    assert (folder / "research" / "skill-rules.md").exists()


def test_serve_records_a_decision_and_stays_in_the_folder(tmp_path):
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer
    from engine import serve
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "cp1")
    (folder / "proposals" / "cp1.json").write_text((SAMPLE / "proposals" / "cp1.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["review", str(folder), "cp1"]) == 0
    server = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(folder.resolve()))
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        page = urllib.request.urlopen(f"http://127.0.0.1:{port}/reviews/cp1.html").read().decode()
        assert "__ENGINE_API" in page and "Our recommendation" in page
        token = re.search(r'__WMA_TOKEN="([^"]+)"', page).group(1)
        body = json.dumps({"checkpoint": "cp1", "approve": True, "picks": ["A1", "A2"], "reviewer": "J", "notes": "matches the calls"}).encode()
        # another website, a missing token, or plain text are all refused
        for headers in ({"Content-Type": "application/json", "X-WMA-Token": token, "Origin": "https://evil.example"},
                        {"Content-Type": "application/json"}, {"Content-Type": "text/plain", "X-WMA-Token": token}):
            with pytest.raises(urllib.error.HTTPError):
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/decide", data=body, headers=headers))
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/brand.md", headers={"Host": "evil.example"}))
        assert Run(folder)._load()["stages"]["cp1"]["status"] != "approved"
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/decide", data=body,
            headers={"Content-Type": "application/json", "X-WMA-Token": token})
        res = json.loads(urllib.request.urlopen(req).read())
        assert res["ok"] and res["next"]
        assert Run(folder)._load()["stages"]["cp1"]["status"] == "approved"
        assert (folder / "visuals" / "cp1.html").exists()
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/../../etc/passwd")
            assert False, "left the folder"
        except urllib.error.HTTPError as ex:
            assert ex.code in (403, 404)
    finally:
        server.shutdown()
        server.server_close()


def test_serve_opens_the_browser_with_a_plain_url(monkeypatch, tmp_path):
    import webbrowser
    from engine import serve
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    opened = []
    monkeypatch.setattr(webbrowser, "open", lambda url, *a, **k: opened.append((url, a, k)) or True)
    monkeypatch.setattr(serve.ThreadingHTTPServer, "serve_forever", lambda self: None)
    monkeypatch.delenv("ENGINE_NO_BROWSER", raising=False)
    serve.serve(folder, port=0, open_browser=True)
    import time
    time.sleep(0.9)
    assert opened and opened[0][0].startswith("http://127.0.0.1:") and not opened[0][2]


@pytest.mark.skipif(not __import__("shutil").which("vale"), reason="needs Vale")
def test_lint_stage_refuses_a_script_with_alerts(tmp_path):
    import subprocess
    if not (ROOT / "styles" / "ai-tells").exists():
        subprocess.run(["vale", "sync"], cwd=ROOT, capture_output=True)
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "lint")
    (folder / "scripts").mkdir(exist_ok=True)
    (folder / "scripts" / "C1.md").write_text((SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["done", str(folder), "lint", "--skip", "test"]) == 0  # the sample passes all four layers
    Run(folder).reopen("lint")
    bad = (SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8").replace("| 1.5-5.5s | Problem | Most", "| 1.5-5.5s | Problem | This is why it matters. Most")
    (folder / "scripts" / "C1.md").write_text(bad, encoding="utf-8")
    assert main(["done", str(folder), "lint", "--skip", "test"]) != 0


def test_final_review_blocks_export_on_a_drifted_script(tmp_path):
    import shutil as _sh
    import subprocess
    from engine import review_final
    folder = tmp_path / "r"
    # Build a finished run the way demo.sh does, without ffmpeg steps
    assert main(["init", str(folder), "--brand", "B", "--offer", "First bag free"]) == 0
    (folder / "production.json").write_text(json.dumps({"maker": "videoclaw", "existing_footage": ["logo"]}), encoding="utf-8")
    for sub in ("scripts", "proposals"):
        (folder / sub).mkdir(exist_ok=True)
    (folder / "concepts.json").write_text((SAMPLE / "concepts.json").read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "scripts" / "C1.md").write_text((SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "brief.json").write_text((SAMPLE / "brief.json").read_text(encoding="utf-8"), encoding="utf-8")
    _sh.copytree(SAMPLE / "research", folder / "research", dirs_exist_ok=True)  # the buyer words have to come from here
    for cp in ("cp1", "cp2", "cp3", "cp3b", "cp4", "cp5", "cp6"):
        (folder / "proposals" / f"{cp}.json").write_text((SAMPLE / "proposals" / f"{cp}.json").read_text(encoding="utf-8"), encoding="utf-8")
    run = Run(folder)
    picks = {"cp1": ["A1", "A2"], "cp2": ["R1"], "cp3": ["C1"], "cp3b": ["S1", "CA1"], "cp4": ["C1"], "cp5": ["C1"], "cp6": ["C1"]}
    for s in STAGES:
        if not run.applies(s):
            continue
        if s.kind == "checkpoint":
            assert main(["decide", str(folder), s.id, "--approve", "--picks", ",".join(picks[s.id]), "--reviewer", "J", "--notes", "ok"]) == 0
        else:
            assert main(["done", str(folder), s.id, "--skip", "test"]) == 0
    assert main(["brief", str(folder), str(folder / "brief.json")]) == 0
    _watched(folder)
    md, blocking = review_final.run(folder)
    assert blocking == 0, md
    (folder / "scripts" / "C1.md").write_text((folder / "scripts" / "C1.md").read_text(encoding="utf-8").replace(
        "1. When was your coffee roasted?", "1. Hi, I am Sam, the founder, and today I want to tell you our story"), encoding="utf-8")
    md, blocking = review_final.run(folder)
    assert blocking >= 1 and "FAIL" in md
    assert main(["export", str(folder)]) != 0


def test_findings_gathers_watched_videos_and_gates_the_stage(tmp_path):
    from engine import findings
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    w = folder / "research" / "watch"
    for d in (SAMPLE / "watch").iterdir():
        (w / d.name).mkdir(parents=True)
        for f in d.iterdir():
            (w / d.name / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    r = findings.build(folder)
    assert r["videos"] == 12 and r["with_findings"] == 12 and not r["incomplete"]
    md = (folder / "research" / "findings.md").read_text(encoding="utf-8")
    assert "hook > problem > proof > offer" in md and "object to lens" in md and "Strongest:" in md
    page = (folder / "visuals" / "findings.html").read_text(encoding="utf-8")
    assert "Hook types that keep showing up" in page and "tastes flat" in page
    # a watched video with no findings blocks the evidence stage
    (w / "v99").mkdir()
    (w / "v99" / "cuts.json").write_text(json.dumps({"video": "x.mp4", "seconds": 10, "shots": 2}), encoding="utf-8")
    run = Run(folder)
    _finish_until(run, "evidence")
    assert main(["done", str(folder), "evidence", "--skip", "test"]) != 0
    (w / "v99" / "findings.json").write_text(json.dumps({"hook_type": "question", "hook_why": "asks", "beats": [{"beat": "hook", "at": 0, "len": 2}],
                                                          "strongest_beat": "hook", "copy": ["the question"]}), encoding="utf-8")
    assert main(["done", str(folder), "evidence", "--skip", "test"]) != 0  # findings alone aren't enough: the structured review is required too
    (w / "v99" / "review.json").write_text((SAMPLE / "watch" / "v1-roaster-bench" / "review.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["done", str(folder), "evidence", "--skip", "test"]) == 0
    # our own cut is never a reference
    (w / "mine").mkdir()
    (w / "mine" / "cuts.json").write_text(json.dumps({"video": "cuts/C1.mp4", "ours": True, "seconds": 15}), encoding="utf-8")
    assert findings.build(folder)["videos"] == 13


def test_pop_recommends_from_findings_and_brief(tmp_path):
    from engine import pop
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    w = folder / "research" / "watch"
    for d in (SAMPLE / "watch").iterdir():
        (w / d.name).mkdir(parents=True)
        for f in d.iterdir():
            (w / d.name / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "brief.json").write_text((SAMPLE / "brief.json").read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "pop.json").write_text((SAMPLE / "pop.json").read_text(encoding="utf-8"), encoding="utf-8")
    r = pop.build(folder)
    assert r["own"] == 3 and r["measured"] >= 2
    md = (folder / "research" / "pop.md").read_text(encoding="utf-8")
    assert "From the analysis" in md and "Measured against the references" in md and "Second cut" in md
    page = (folder / "visuals" / "pop.html").read_text(encoding="utf-8")
    assert "Make the video land harder" in page and "Do:" in page
    # without pop.json, the measured list still stands
    (folder / "pop.json").unlink()
    r2 = pop.build(folder)
    assert r2["own"] == 0 and r2["measured"] == r["measured"]
    # the hand-off page offers it as path 4
    from engine import handoff
    handoff.build(folder)
    assert "Make it pop" in (folder / "handoff.html").read_text(encoding="utf-8")


def test_watched_videos_play_on_the_pages(tmp_path):
    """watch keeps the file; findings, gallery, and review pages embed a player; the server streams ranges."""
    import shutil
    from engine import gallery, media, review_page, watch
    if not shutil.which("ffmpeg"):
        return
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    src = tmp_path / "ref.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=180x320:rate=12", "-t", "3", "-pix_fmt", "yuv420p", str(src)], check=True)
    out = folder / "research" / "watch" / "v1"
    watch.watch(src, out)
    assert (out / "video.mp4").exists() and media.file_for(folder, "v1") is not None
    (out / "findings.json").write_text(json.dumps({"video": "ref", "source": "https://x.test/ref", "kind": "outlier", "hook_type": "question", "hook_why": "asks",
                                                   "beats": [{"beat": "hook", "at": 0, "len": 1}], "strongest_beat": "hook", "copy": ["ask"]}), encoding="utf-8")
    assert media.find(folder, "https://x.test/ref") == "v1"
    main(["findings", str(folder)])
    assert "<video" in (folder / "visuals" / "findings.html").read_text(encoding="utf-8")
    page = gallery.build(folder).read_text(encoding="utf-8")
    assert "<video" in page and "Organic outliers" in page
    (folder / "proposals").mkdir(exist_ok=True)
    (folder / "proposals" / "cp3b.json").write_text(json.dumps({"checkpoint": "cp3b", "question": "q", "groups": [{"id": "primary", "label": "P", "min": 1, "max": 1, "columns": []}],
                                                                "options": [{"id": "S1", "group": "primary", "title": "t", "why": "w", "sources": ["https://x.test/ref"], "fields": {}}]}), encoding="utf-8")
    html = review_page.build(folder, "cp3b").read_text(encoding="utf-8")
    assert "<video" in html and "research/watch/v1/video.mp4" in html
    # range requests
    import threading, urllib.request
    from engine import serve
    httpd = serve.make_server(folder, 0) if hasattr(serve, "make_server") else None
    if httpd is None:
        return
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/research/watch/v1/video.mp4", headers={"Range": "bytes=0-9"})
        with urllib.request.urlopen(req) as r:
            assert r.status == 206 and len(r.read()) == 10 and r.headers["Content-Range"].startswith("bytes 0-9/")
    finally:
        httpd.shutdown()


def test_dashboard_starts_itself_and_survives(tmp_path, monkeypatch):
    """init/review start a detached dashboard that keeps answering after the command returns."""
    import urllib.request
    from engine import dashboard
    monkeypatch.delenv("ENGINE_NO_DASHBOARD", raising=False)
    monkeypatch.setenv("ENGINE_NO_BROWSER", "1")
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    url = dashboard.running(folder)
    assert url, "dashboard should be up after init"
    try:
        with urllib.request.urlopen(url + "journey.html", timeout=3) as r:
            assert r.status == 200 and b"WMA journey" in r.read()
        assert dashboard.ensure(folder, "journey.html") == url + "journey.html"  # reused, not a second server
    finally:
        pid = None
        import json as _j
        info = _j.loads((folder / ".dashboard.json").read_text(encoding="utf-8"))
        pid = info.get("pid")
        if pid:
            import signal
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass


def _watched(folder):
    """Mark every source video in style.json as watched, as ./wma watch would."""
    sj = json.loads((Path(folder) / "style.json").read_text(encoding="utf-8"))
    for i, src in enumerate((sj.get("primary") or {}).get("sources") or []):
        d = Path(folder) / "research" / "watch" / f"w{i}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "findings.json").write_text(json.dumps({"source": src}), encoding="utf-8")


def _sample_run(tmp_path):
    """A run with the sample research, labels, reviews, concepts, and production profile."""
    import shutil
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    shutil.copytree(SAMPLE / "research", folder / "research", dirs_exist_ok=True)
    shutil.copytree(SAMPLE / "watch", folder / "research" / "watch", dirs_exist_ok=True)
    for name in ("concepts.json", "production.json", "scorecard.json"):
        shutil.copy(SAMPLE / name, folder / name)
    return folder


def test_video_review_screens_by_the_rules(tmp_path):
    from engine import videoreview
    folder = _sample_run(tmp_path)
    rows = {r["id"]: r for r in videoreview.load(folder)}
    assert rows["v1-roaster-bench"]["screened"] and rows["v1-roaster-bench"]["quality"] == 7.81
    assert any("General" in x for x in rows["v17-myth-fact"]["reasons"])            # General audience never screens
    assert any("below 5x" in x for x in rows["v19-day-in-life"]["reasons"])         # organic outlier under 5x
    assert any("awareness confidence" in x for x in rows["v21-price-shock"]["reasons"])
    assert any("payoff" in x for x in rows["v8-slow-pour"]["reasons"])
    req = videoreview.request(folder, "v1-roaster-bench")
    assert req["count"] == "6 labels, 4 scores, 6 probes" and any(c["name"] == "Unknown" for c in req["questions"]["hook"]["choices"])
    bad = dict(json.loads((folder / "research/watch/v1-roaster-bench/review.json").read_text(encoding="utf-8")))
    bad["labels"]["hook"] = {"value": "Made up", "confidence": 0.9}
    assert any("isn't in labels.json" in p for p in videoreview.problems(bad, videoreview.taxonomy(folder)))


def test_dedupe_by_source_and_file(tmp_path):
    import shutil
    from engine import dedupe, watch
    assert dedupe.canonical("https://www.facebook.com/ads/library/?id=123456789012&ref=x") == "meta:123456789012"
    assert dedupe.canonical("123456789012") == "meta:123456789012"
    assert dedupe.canonical("https://www.tiktok.com/@a/video/99?is_from_webapp=1") == "tiktok.com/@a/video/99"
    folder = _sample_run(tmp_path)
    assert dedupe.seen(folder, "https://example.com/v1/") == "v1-roaster-bench"
    assert dedupe.seen(folder, "https://example.com/nope") is None
    if shutil.which("ffmpeg"):
        clip = tmp_path / "c.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=180x320:rate=12", "-t", "2", "-pix_fmt", "yuv420p", str(clip)], check=True)
        watch.watch(clip, folder / "research" / "watch" / "x1")
        with pytest.raises(ValueError, match="Already watched as x1"):
            watch.watch(clip, folder / "research" / "watch" / "x2")


def test_report_writes_every_table_and_page(tmp_path):
    from engine import report
    folder = _sample_run(tmp_path)
    r = report.build(folder)
    assert r["angles"] == 7 and r["reviews"] == 12 and r["screened"] >= 4 and r["cells"] == 7 * 10 * 6
    for name in ("ranking", "video-reviews", "cells", "picks", "sources"):
        assert (folder / "research" / f"{name}.csv").exists()
    with (folder / "research" / "picks.csv").open(encoding="utf-8") as f:
        picks = {p["id"]: p for p in csv.DictReader(f)}
    assert "v1-roaster-bench" in picks["C1"]["screened"] and "no screened match" in picks["C3"]["gaps"]
    scoring_html = (folder / "visuals" / "scoring.html").read_text(encoding="utf-8")
    assert "The five steps" in scoring_html and "Untapped" in scoring_html and 'data-comment="angle:A1"' in scoring_html.replace("'", '"')
    assert "Every video, reviewed" in (folder / "visuals" / "report.html").read_text(encoding="utf-8")


def test_scorecard_judges_concepts_before_video(tmp_path):
    from engine import scorecard
    folder = _sample_run(tmp_path)
    cards = {c["id"]: c for c in scorecard.build(folder)["cards"]}
    assert cards["C1"]["total"] >= 70 and cards["C1"]["verdict"] == "Ready for a video"
    assert cards["C1"]["rows"]["words"][0] == 4 and cards["C1"]["rows"]["reference"][0] == 4
    assert cards["C3"]["total"] < cards["C1"]["total"]
    (folder / "scorecard.json").unlink()
    again = {c["id"]: c for c in scorecard.build(folder)["cards"]}
    assert again["C1"]["missing"] == ["proof", "hook"]


def test_comments_round_trip(tmp_path):
    import threading, urllib.request
    from engine import comments, serve
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    httpd = serve.make_server(folder, 0)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        body = json.dumps({"page": "visuals/scoring.html", "anchor": "angle:A1", "label": "A1", "text": "Demand looks too high", "author": "Jo"}).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/comment", data=body,
                                     headers={"Content-Type": "application/json", "X-WMA-Token": httpd.RequestHandlerClass.token})
        with urllib.request.urlopen(req) as r:
            cid = json.loads(r.read())["comment"]["id"]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/journey.html") as r:
            assert b"cm-fab" in r.read()  # the comment layer is on every served page
        bad = urllib.request.Request(f"http://127.0.0.1:{port}/api/comment", data=body, headers={"Content-Type": "application/json", "Origin": "https://evil.test", "X-WMA-Token": httpd.RequestHandlerClass.token})
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(bad)
    finally:
        httpd.shutdown()
    assert [c["text"] for c in comments.open_comments(folder)] == ["Demand looks too high"]
    assert main(["comments", str(folder), "--resolve", cid, "--reply", "Lowered it"]) == 0
    c = comments.all_comments(folder)[0]
    assert c["status"] == "resolved" and c["replies"][0]["text"] == "Lowered it"
    assert comments.open_comments(folder) == []


def test_research_activity_shows_every_source_and_search(tmp_path):
    from engine import activity
    folder = _sample_run(tmp_path)
    assert main(["searched", str(folder), "--source", "Trustpilot", "--what", "competitor reviews", "--query", "Brand A", "--found", "6",
                 "--usd", "0.04", "--provider", "treg", "--tool", "reviews"]) == 0
    rows = activity.entries(folder)
    assert rows[0]["source"] == "Trustpilot" and rows[0]["found"] == "6"
    assert "review" in (folder / "costs.csv").read_text(encoding="utf-8")  # paid searches land in costs too
    titles = [t for t, _, _, _ in activity.summary(folder)]
    assert {"Competitor reviews", "Your reviews", "Reddit and Google", "Meta Ad Library", "Google search volume", "Videos watched"} <= set(titles)
    page = (folder / "visuals" / "research.html").read_text(encoding="utf-8")
    assert "What Claude searched and scraped" in page and "Brand A" in page and "https://example.com/r1" in page
    assert "What Claude searched and scraped" in (folder / "journey.html").read_text(encoding="utf-8")


def test_opportunity_matrix_shows_cells_scores_and_working(tmp_path):
    from engine import matrix
    folder = _sample_run(tmp_path)
    d = matrix.data(folder)
    cell = d["cells"][("Home espresso owner", "problem")]
    assert [r["id"] for r in cell["angles"]] == ["A1"] and "v1-roaster-bench" in cell["screened"]
    assert d["cells"][("Office manager", "problem")]["angles"][0]["untapped"]
    assert len(d["grids"]) == 3 and d["grids"][0]["cells"][("Founder-led demo", "Object to lens")]["proven"]
    page = matrix.page(folder).read_text(encoding="utf-8")
    assert "How every score is worked out" in page and "scoring.html#angle-A1" in page and "No angle yet" in page
    # the strongest cell is selected on load, and every cell's detail is in the HTML, so it reads with scripts off
    assert page.count("class='detail'") == page.count("class='cell'") and "aria-pressed='true'" in page
    assert "73.6" in page and "x 1.5" in page and "Ranked 1 of 7" in page and "fonts.googleapis" not in page
    concept = json.loads((SAMPLE / "concepts.json").read_text(encoding="utf-8"))[0]
    why = matrix.why_html(folder, concept)
    assert "Ranked <b>1 of 7</b>" in why and "110.4" in why and "matrix.html" in why


def test_concept_pick_page_lists_ranked_concepts_and_wires_approve(tmp_path):
    from engine import review_page
    folder = _sample_run(tmp_path)
    (folder / "proposals").mkdir(exist_ok=True)
    shutil.copy(SAMPLE / "proposals" / "cp3.json", folder / "proposals" / "cp3.json")
    page = review_page.build(folder, "cp3").read_text(encoding="utf-8")
    assert "Pick one concept to test" in page and "Approve C1" in page and "/api/decide" in page
    assert "Weakest point" in page and "The angle behind it" in page and "See it in the matrix" in page
    # one panel per concept, recommended one shown first, no orange risk boxes
    assert page.count("class='cpanel'") == page.count("class='cpbtn'") >= 3
    assert "data-c='C1' aria-pressed='true'" in page and "class='risk'" not in page


def test_dashboard_ignores_a_server_for_another_run(tmp_path, monkeypatch):
    from engine import dashboard, serve
    a, b = _sample_run(tmp_path / "a"), _sample_run(tmp_path / "b")
    srv = serve.make_server(a, 0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        dashboard.record(a, port)
        dashboard.record(b, port)  # a stale port that now belongs to run a
        assert dashboard.running(a) and not dashboard.running(b)
    finally:
        srv.shutdown()


def test_test_mode_labels_dummy_data_and_claude_decisions(tmp_path):
    from engine import journey
    folder = tmp_path / "t"
    env = dict(os.environ, ENGINE_NO_DASHBOARD="1")
    out = subprocess.run([sys.executable, "-m", "engine", "init", str(folder), "--brand", "Test Co (dummy data)", "--test", "--decide", "claude"],
                         capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    assert "Test mode: dummy data" in out.stdout and "Claude takes its own recommendation" in out.stdout
    assert (folder / "assets").is_dir() and (folder / "visuals").is_dir()
    run = Run(folder)
    assert run.test_mode() == {"decide": "claude"}
    for sid in ("kickoff", "production", "listening", "primary-research", "ads-audit", "competitors", "reviews", "own-reviews", "building-blocks"):
        run.complete(sid, skip="test")
    _proposals(folder)
    run.review("cp1", "Claude (test mode)", True, "the recommendation", _picks(folder, "cp1"))
    page = journey.build(folder).read_text(encoding="utf-8")
    assert "Claude approved, test mode" in page and "Test run with dummy data" in page


def test_run_end_says_complete_and_handoff_follows(tmp_path):
    from engine import handoff, journey
    folder = tmp_path / "e"
    run = Run.init(folder, "Endco")
    _proposals(folder)
    for s, st in run.status():
        if st == "not needed":
            continue
        if s.kind == "checkpoint":
            run.review(s.id, "Jo", True, "ok", _picks(folder, s.id))
        else:
            run.complete(s.id, skip="test")
    (folder / "plan.md").write_text("# plan\n", encoding="utf-8")
    from engine import export as _ex
    card = journey.next_card(Run(folder))
    assert "out of date" in card or "changed since" in card  # plan.md not written by export
    st = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    st["exported"] = {"fingerprint": _ex._run_fingerprint(folder)}
    (folder / "state.json").write_text(json.dumps(st), encoding="utf-8")
    card = journey.next_card(Run(folder))
    assert "COMPLETE" in card and "engine export" not in card
    html = handoff.build(folder).read_text(encoding="utf-8")
    assert "your WMA run is complete" in html and "time to make your WMA video" not in html


def test_rank_visual_matches_formula_and_explains_over_100():
    from engine import scoring
    ranked = scoring.rank_file(SAMPLE / "research" / "angles.csv")
    v = scoring.rank_visual(ranked)
    assert ranked[0]["score"] > 100 and "aren't out of 100" in v["table"]["rows"][0][0]
    assert "0.70 + 0.30" in " ".join(v["flow"][1]["items"]) and "50 points" not in json.dumps(v)


# ---- from the bug report (Dec 18): each one reproduced first, then fixed ----

def test_no_stage_closes_on_a_blank_run(tmp_path):
    folder = tmp_path / "blank"
    assert main(["init", str(folder), "--brand", "A"]) == 0
    for s in STAGES:
        if s.kind != "checkpoint" and Run(folder).applies(s):
            assert main(["done", str(folder), s.id]) != 0, s.id  # out of order, or no output yet
    assert Run(folder).next_stage().id == "kickoff"


def test_changing_a_decision_resets_everything_after_it(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    _finish_until(run, "videoclaw")
    assert run._load()["stages"]["cp4"]["status"] == "approved"
    assert "copy" in run.would_reset("cp3")
    reset = run.review("cp3", "Jo", True, "try the latte angle", ["C2"])
    st = run._load()["stages"]
    assert {"references", "cp3b", "brief", "copy", "lint", "cp4"} <= set(reset)
    assert st["cp4"]["status"] == "pending" and st["references"].get("stale")
    assert run.next_stage().id == "references"
    # sending checkpoint 4 back reopens the script, and the lint after it
    _finish_until(run, "videoclaw")
    run.review("cp4", "Jo", False, "hook is too slow")
    assert run.next_stage().id == "copy" and run._load()["stages"]["lint"]["status"] == "pending"


def test_picks_are_checked_against_the_proposal(tmp_path):
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "cp3")
    base = ["decide", str(folder), "cp3", "--approve", "--reviewer", "J", "--notes", "x"]
    assert main(base + ["--picks", "NOPE"]) != 0          # not an option
    assert main(base + ["--picks", "C1,C2,C4"]) != 0      # checkpoint 3 picks one
    assert main(base) != 0                                # none picked
    assert main(["decide", str(folder), "cp3", "--approve", "--picks", "C1", "--notes", "x"]) != 0  # no reviewer
    (folder / "proposals" / "cp3.json").unlink()
    assert main(base + ["--picks", "C1"]) != 0            # no proposal, nothing to pick from


def _plan_run(tmp_path):
    """A run approved through checkpoint 4 with the sample brief, script, and research."""
    import shutil as _sh
    folder = tmp_path / "p"
    assert main(["init", str(folder), "--brand", "B", "--offer", "First bag free"]) == 0
    (folder / "production.json").write_text(json.dumps({"maker": "videoclaw", "existing_footage": ["logo"]}), encoding="utf-8")
    for name in ("concepts.json", "brief.json"):
        _sh.copy(SAMPLE / name, folder / name)
    _sh.copy(SAMPLE / "scripts" / "C1.md", folder / "scripts" / "C1.md")
    _sh.copytree(SAMPLE / "research", folder / "research", dirs_exist_ok=True)
    _proposals(folder)
    picks = {"cp1": ["A1", "A2"], "cp2": ["R1"], "cp3": ["C1"], "cp3b": ["S1", "CA1"], "cp4": ["C1"]}
    for s in STAGES:
        if s.id == "videoclaw":
            break
        if not Run(folder).applies(s):
            continue
        if s.kind == "checkpoint":
            assert main(["decide", str(folder), s.id, "--approve", "--picks", ",".join(picks[s.id]), "--reviewer", "J", "--notes", "ok"]) == 0
        else:
            assert main(["done", str(folder), s.id, "--skip", "test"]) == 0
        if s.id == "references":
            pass
        if s.id == "brief":
            assert main(["brief", str(folder), str(folder / "brief.json")]) == 0
    _watched(folder)
    return folder


def test_plan_exports_after_checkpoint_4_and_final_review_catches_mismatches(tmp_path):
    from engine import review_final
    folder = _plan_run(tmp_path)
    md, blocking = review_final.run(folder)
    assert blocking == 0, md
    assert main(["export", str(folder)]) == 0 and (folder / "plan.md").exists()
    # the brief file falls behind brief.json: the final review rebuilds it, and flags the change since checkpoint 4
    b = json.loads((folder / "brief.json").read_text(encoding="utf-8"))
    b["offer"] = "First bag free, then $9 a bag"
    (folder / "brief.json").write_text(json.dumps(b), encoding="utf-8")
    md, blocking = review_final.run(folder)
    assert "$9 a bag" in (folder / "videoclaw-brief.md").read_text(encoding="utf-8")
    assert blocking >= 1 and "Changed after approval: brief.json" in md
    # checkpoint 3 changes to another concept: the brief and the script no longer match it
    Run(folder).review("cp3", "J", True, "switch", ["C2"])
    md, blocking = review_final.run(folder)
    assert "Brief: C1" in md and blocking >= 2


def test_video_stage_needs_a_video_in_cuts(tmp_path):
    folder = _plan_run(tmp_path)
    assert main(["done", str(folder), "videoclaw"]) != 0
    (folder / "cuts" / "C1.mp4").write_bytes(b"\x00" * 16)
    assert main(["done", str(folder), "videoclaw"]) == 0


def test_script_checks_blank_words_invented_quotes_and_false_alarms():
    from engine import rules
    text = (SAMPLE / "scripts" / "C1.md").read_text(encoding="utf-8")
    corpus = rules.research_text(SAMPLE)  # SAMPLE has no state.json, but research_text only reads files
    blank = text.replace('- "tastes flat"\n- "roast date"', '- ""')
    assert not next(r for r in rules.check_script(blank) if "buyer's own words" in r["rule"])["ok"]
    invented = text.replace('- "roast date"', '- "I made RM 1 million in 30 minutes"')
    assert not rules.check_sources(invented, corpus)[0]["ok"]
    assert rules.check_sources(text, corpus)[0]["ok"]
    assert not rules.asks_to_film("A track record of sold-out dates") and rules.asks_to_film("Film the founder at the bench")
    ranged = text + "\nPrice: RM 397\u2013488\n"
    assert next(r for r in rules.check_script(ranged) if r["rule"] == "No em dashes")["ok"]
    notfor = text.replace("not for", "for")
    assert not next(r for r in rules.check_script(notfor) if "not for" in r["rule"])["ok"]


def test_lint_keeps_numbers_and_runs_from_any_folder(tmp_path, monkeypatch):
    from engine import lint
    lines = [t for _, t in lint.extract("## Primary text\n1. 4.8 stars from 111 reviews\n- 5 seats left\n")]
    assert lines == ["4.8 stars from 111 reviews", "5 seats left"]
    assert lint.CONFIG.exists()


def test_frames_land_on_the_second_and_long_videos_split_the_sheet(tmp_path):
    import shutil as _sh
    import subprocess
    if not _sh.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    from engine import watch
    from PIL import Image
    v = tmp_path / "ramp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=64x64:r=30,format=gray,geq=lum='min(255,T*30)'",
                    "-t", "7", "-pix_fmt", "yuv420p", str(v)], check=True)
    info = watch.watch(v, tmp_path / "w")
    for k, f in enumerate(sorted((tmp_path / "w" / "frames").glob("f_*.jpg"))):
        px = list(Image.open(f).convert("L").getdata())
        assert abs(sum(px) / len(px) / 30 - k) < 0.1  # frame k+1 shows second k
    info = watch.watch(v, tmp_path / "w2", every=0.1, force=True)
    assert len(info["sheets"]) == 2  # 70 frames, 60 a sheet


def test_findings_patterns_need_two_videos():
    from engine import findings
    items = [{"complete": True, "info": {}, "findings": {"hook_type": "Question", "strongest_beat": "42s", "beats": [{"beat": "hook"}], "copy": ["a"]}},
             {"complete": True, "info": {}, "findings": {"hook_type": "question", "strongest_beat": "proof: the date", "beats": [{"beat": "hook"}], "copy": ["b"]}}]
    pat = findings.patterns(items)
    assert pat["hook_types"] == [("question", 2)] and pat["strongest_beats"] == [] and pat["copy"] == []


def test_budget_refuses_paid_calls_past_it(tmp_path):
    folder = tmp_path / "b"
    assert main(["init", str(folder), "--brand", "B", "--budget", "0.05"]) == 0
    assert main(["cost", str(folder), "--provider", "treg", "--tool", "kw", "--usd", "0.04"]) == 0
    assert main(["cost", str(folder), "--provider", "treg", "--tool", "kw", "--usd", "0.04"]) != 0
    assert main(["budget", str(folder), "--usd", "1"]) == 0
    assert main(["cost", str(folder), "--provider", "treg", "--tool", "kw", "--usd", "0.04"]) == 0


def test_audit_reads_other_currencies():
    from engine import ads_audit
    assert ads_audit._num("RM1,234.50") == 1234.5 and ads_audit._num("\u20ac12") == 12.0
    assert ads_audit.currency([{"Amount spent (MYR)": "RM1,234.50"}]) == "RM "


def test_every_skill_header_is_valid_yaml():
    yaml = pytest.importorskip("yaml")
    for f in sorted((ROOT / "skills").glob("*/SKILL.md")):
        head = yaml.safe_load(f.read_text(encoding="utf-8").split("---")[1])
        assert head["name"] == f.parent.name and head["description"], f


def test_reviews_and_reddit_count_as_evidence_at_half_weight():
    base = {"id": "A", "audience": "x", "awareness": "problem", "value": 5, "confidence": 1, "demand": 50}
    none = scoring.explain(dict(base))
    calls = scoring.explain(dict(base, buyer_mentions=5))
    posts = scoring.explain(dict(base, review_mentions=5))
    many = scoring.explain(dict(base, review_mentions=30, buyer_mentions=5, complaint_match=1))
    assert none["boost"] == 1 and none["untapped"]
    assert posts["boost"] == 1.2 and calls["boost"] == 1.4 and not posts["untapped"]  # half the weight of interviews
    assert many["boost"] == 1.5  # still capped


def test_the_chosen_video_tool_is_named_everywhere(tmp_path):
    from engine import brief, journey
    folder = tmp_path / "t"
    assert main(["init", str(folder), "--brand", "T"]) == 0
    prof = json.loads((folder / "production.json").read_text(encoding="utf-8"))
    prof.update({"maker": "videoclaw", "tool": "VideoMaven"})
    (folder / "production.json").write_text(json.dumps(prof), encoding="utf-8")
    page = journey.build(folder).read_text(encoding="utf-8")
    assert "VideoMaven" in page and "VideoClaw" not in page
    from engine import style
    b = json.loads((SAMPLE / "brief.json").read_text(encoding="utf-8"))
    b["style"] = style.resolve(json.loads((SAMPLE / "proposals" / "cp3b.json").read_text(encoding="utf-8")), ["S1", "CA1"])
    b = brief.prepare(folder, b)
    md = brief.to_markdown(b)
    assert "VideoMaven" in md and "VideoClaw" not in md


# ---- from the five-run test report (Dec 18) ----

def test_money_and_counts_refuse_nan_negative_and_inf(tmp_path):
    folder = tmp_path / "m"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    for bad in ("nan", "-1", "inf"):
        with pytest.raises(SystemExit):
            main(["cost", str(folder), "--usd", bad, "--what", "x"])
        with pytest.raises(SystemExit):
            main(["budget", str(folder), "--usd", bad])
    with pytest.raises(SystemExit):
        main(["searched", str(folder), "--source", "g", "--what", "x", "--found", "-3"])


def test_changing_style_or_concepts_after_cp4_blocks_export(tmp_path):
    from engine import review_final
    folder = _plan_run(tmp_path)
    assert review_final.run(folder)[1] == 0
    c = json.loads((folder / "concepts.json").read_text(encoding="utf-8"))
    (folder / "concepts.json").write_text(json.dumps(c) + " ", encoding="utf-8")
    md, blocking = review_final.run(folder)
    assert blocking >= 1 and "concepts" in md


def test_unwatched_video_to_copy_blocks_export(tmp_path):
    import shutil as _sh
    from engine import review_final
    folder = _plan_run(tmp_path)
    _sh.rmtree(folder / "research" / "watch" / "w0")
    md, blocking = review_final.run(folder)
    assert blocking >= 1 and "Not watched" in md


def test_broken_production_json_never_switches_the_path(tmp_path):
    folder = tmp_path / "pj"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    (folder / "production.json").write_text(json.dumps({"maker": "film"}), encoding="utf-8")
    _finish_until(run, "production")
    run.complete("production")
    (folder / "production.json").write_text('{"maker": "videoclaw",', encoding="utf-8")
    assert Run(folder).mode() == "film"
    assert "valid JSON" in (Run(folder).output_problem("production") or "")


def test_watch_refuses_a_non_video_and_leaves_no_folder(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    from engine import watch
    bad = tmp_path / "x.mp4"
    bad.write_text("not a video", encoding="utf-8")
    out = tmp_path / "w" / "x"
    with pytest.raises(ValueError):
        watch.watch(bad, out)
    assert not out.exists()


def test_film_mode_handoff_and_plan_name_no_tool(tmp_path):
    from engine import production
    assert "VideoClaw" not in production.name_tool("Paste the brief into VideoClaw", production.FILM)
    assert production.name_tool("Paste the brief into VideoClaw", "VideoMaven") == "Paste the brief into VideoMaven"
