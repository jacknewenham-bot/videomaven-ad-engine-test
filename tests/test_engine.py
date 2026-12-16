import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import diversity, export, lint, review_page, reviews, scoring  # noqa: E402
from engine.cli import main  # noqa: E402
from engine.run import GateError, Run  # noqa: E402
from engine.stages import STAGES  # noqa: E402

SAMPLE = ROOT / "examples" / "sample"


def _finish_until(run, stop_id):
    for s in STAGES:
        if s.id == stop_id:
            return
        if s.kind == "checkpoint":
            run.review(s.id, "tester", True, "looks right")
        else:
            run.complete(s.id)


def test_gate_blocks_work_past_unapproved_checkpoint(tmp_path):
    run = Run.init(tmp_path / "r", "Brand")
    _finish_until(run, "cp1")
    with pytest.raises(GateError):
        run.complete("plan")
    run.review("cp1", "founder", True, "avatars match the calls")
    run.complete("plan")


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
        run.complete("plan")
    log = (tmp_path / "r" / "decisions.jsonl").read_text().splitlines()
    assert json.loads(log[0])["decision"] == "rejected"


def test_full_run_completes_and_exports(tmp_path):
    run = Run.init(tmp_path / "r", "Brand", "Offer")
    _finish_until(run, None)
    assert run.next_stage() is None
    plan = export.build(tmp_path / "r").read_text()
    assert "# Ad plan: Brand" in plan and "Checkpoint 3" in plan


def test_scoring_favors_buyer_evidence():
    base = {"id": "a", "avatar": "x", "awareness": "problem", "value": 4, "confidence": 0.7, "demand": 50, "buyer_mentions": 0, "complaint_match": 0}
    with_buyers = dict(base, id="b", buyer_mentions=5, complaint_match=1)
    ranked = scoring.rank([base, with_buyers])
    assert ranked[0]["id"] == "b"
    with pytest.raises(ValueError):
        scoring.score_angle(dict(base, awareness="curious"))


def test_sample_angles_rank():
    ranked = scoring.rank_file(SAMPLE / "research" / "angles.csv")
    assert ranked[0]["id"] == "A1"


def test_diversity_flags_variation_and_gaps():
    concepts = json.loads((SAMPLE / "concepts.json").read_text())
    result = diversity.check(concepts)
    assert result["variations"] == [{"id": "C6", "same_as": "C1"}]
    assert result["counts"]["concepts"] == 5
    passing = diversity.check(concepts[:5])
    assert passing["passes"], passing


def test_review_themes():
    rows = reviews.load(SAMPLE / "research" / "reviews.csv")
    assert len(rows) == 7  # the five-star review is dropped
    themes = {t["theme"]: t["count"] for t in reviews.themes(rows)}
    assert themes["slow turnaround"] >= 2
    assert "Where competitors lose" in reviews.to_markdown(reviews.themes(rows))


def test_lint_extracts_only_spoken_and_ad_copy():
    text = (SAMPLE / "scripts" / "C1.md").read_text()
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
    proposal = json.loads((SAMPLE / "proposals" / "cp3.json").read_text())
    proposal["options"][0]["title"] = "<script>alert(1)</script>"
    html = review_page.render(proposal)
    assert "Recommended" in html and "<script>alert(1)</script>" not in html.split('id="proposal"')[0]
    assert html.count("' checked>") == 3


def test_cli_review_and_decide(tmp_path, capsys):
    folder = tmp_path / "r"
    assert main(["init", str(folder), "--brand", "B"]) == 0
    run = Run(folder)
    _finish_until(run, "cp3")
    (folder / "proposals").mkdir(exist_ok=True)
    (folder / "proposals" / "cp3.json").write_text((SAMPLE / "proposals" / "cp3.json").read_text())
    assert main(["review", str(folder), "cp3"]) == 0
    assert (folder / "reviews" / "cp3.html").exists()
    decision = tmp_path / "d.json"
    decision.write_text(json.dumps({"checkpoint": "cp3", "reviewer": "J", "approve": True, "picks": ["C1", "C4"], "notes": "strongest proof"}))
    assert main(["decide", str(folder), "cp3", str(decision)]) == 0
    assert json.loads((folder / "state.json").read_text())["stages"]["cp3"]["picks"] == ["C1", "C4"]
    assert main(["done", str(folder), "copy"]) == 0  # assets not done yet is fine; gates are checkpoints only


def test_production_profile_blocks_unproducible_formats():
    from engine import production
    concepts = json.loads((SAMPLE / "concepts.json").read_text())
    no_people = {"on_camera": {"available": False}, "human_voiceover": {"available": False}, "statics_ok": True, "screenshots": True}
    rows = {r["id"]: r for r in production.feasible(concepts, no_people)}
    assert not rows["C2"]["ok"] and "on_camera" in rows["C2"]["missing"]
    assert rows["C3"]["ok"]  # carousel static
    sample = production.load(SAMPLE / "production.json")
    assert all(r["ok"] for r in production.feasible(concepts, sample))
    text = production.limits_text(no_people)
    assert "No one on camera" in text and "No voice" in text


def test_production_stage_sits_before_concepts():
    ids = [s.id for s in STAGES]
    assert ids.index("rank") < ids.index("production") < ids.index("concepts")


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
    assert "Acme" in (folder / "brand.md").read_text()
    assert (folder / "production.json").exists() and (folder / "proposals").is_dir()


def test_every_checkpoint_has_a_renderable_starter_proposal():
    for cp in ("cp1", "cp2", "cp3", "cp4", "cp5"):
        proposal = json.loads((ROOT / "templates" / "proposals" / f"{cp}.json").read_text())
        assert proposal["checkpoint"] == cp
        assert "Recommended" in review_page.render(proposal)
