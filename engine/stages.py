"""The ordered stages of an ad engine run.

Each stage is a step (work gets done), an input (a person supplies something),
or a checkpoint (a person approves before anything after it can start).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stage:
    id: str
    name: str
    kind: str  # "step", "input", or "checkpoint"
    owner: str
    skill: str = ""
    must_have: bool = False


STAGES = [
    Stage("primary-research", "Primary research: customer interviews and sales calls", "step", "founder", "customer-research"),
    Stage("ads-audit", "Own ads audit: their campaigns, videos, and performance", "step", "system", "own-ads-audit"),
    Stage("competitors", "Enter your direct competitors", "input", "founder", "competitor-reviews"),
    Stage("reviews", "Audit competitors' negative reviews: where they lose", "step", "system", "competitor-reviews"),
    Stage("own-reviews", "Scrape your own reviews: where you win", "step", "system", "competitor-reviews"),
    Stage("building-blocks", "Concept building blocks", "step", "system", "meta-ad-concepts"),
    Stage("cp1", "Checkpoint 1: approve building blocks", "checkpoint", "founder"),
    Stage("plan", "Plan the research", "step", "system", "opportunity-research"),
    Stage("evidence", "Collect evidence", "step", "system", "opportunity-research"),
    Stage("cp2", "Checkpoint 2: review the evidence", "checkpoint", "ads expert"),
    Stage("rank", "Rank angles", "step", "system", "opportunity-research"),
    Stage("production", "Production check: what can you film, record, or show?", "input", "founder"),
    Stage("concepts", "Concept matrix", "step", "system", "meta-ad-concepts"),
    Stage("cp3", "Checkpoint 3: choose what to test", "checkpoint", "ads expert + founder", must_have=True),
    Stage("assets", "Gather real assets", "step", "founder"),
    Stage("copy", "Write hooks, scripts, and ad copy", "step", "system", "meta-ad-copy"),
    Stage("lint", "Vale lint loop", "step", "system", "script-lint"),
    Stage("cp4", "Checkpoint 4: expert review", "checkpoint", "ads expert", must_have=True),
    Stage("record", "Record and edit with real people", "step", "founder"),
    Stage("launch", "Launch, one campaign per concept", "step", "ads expert"),
    Stage("cp5", "Checkpoint 5: weekly results", "checkpoint", "ads expert"),
]

BY_ID = {s.id: s for s in STAGES}


def index_of(stage_id: str) -> int:
    if stage_id not in BY_ID:
        raise KeyError(f"Unknown stage '{stage_id}'. Known: {', '.join(BY_ID)}")
    return [s.id for s in STAGES].index(stage_id)
