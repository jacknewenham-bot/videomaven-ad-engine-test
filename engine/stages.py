"""The ordered stages of an ad engine run, with what each one asks of the user.

kind: "step" (the system does work), "input" (the user supplies something),
or "checkpoint" (a person approves before anything after it can start).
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
    phase: str = ""
    what: str = ""
    you_do: str = ""  # empty means nothing needed from the user
    output: str = ""


STAGES = [
    Stage("kickoff", "Kickoff interview", "input", "you", "ad-engine", phase="1. Kickoff",
          what="Claude asks about the brand, offer, customers, proof, competitors, and how you'll share ad data.",
          you_do="Answer the questions, one group at a time. About 10 minutes.",
          output="brand.md"),
    Stage("production", "Production check: what can you film, record, or show?", "input", "you", "ad-engine", phase="1. Kickoff",
          what="Asked up front because it reshapes the whole ad plan: can you film people, record voice, share screen recordings or screenshots, use existing footage or client clips?",
          you_do="Answer the production questions. About 5 minutes.",
          output="production.json"),
    Stage("primary-research", "Primary research: customer interviews and sales calls", "step", "you + Claude", "customer-research", phase="2. Research",
          what="Claude analyzes customer interviews and sales calls (won, lost, and stalled) for reasons to buy, objections, and phrases.",
          you_do="Share interview transcripts or recordings, and two or three sales calls of each kind. Claude can give you the interview guide first.",
          output="research/primary-research.md"),
    Stage("ads-audit", "Own ads audit: your campaigns, videos, and performance", "step", "you + Claude", "own-ads-audit", phase="2. Research",
          what="Claude scores every ad you've run: hook rate, hold rate, CTR, cost per result. Then it watches winners and losers.",
          you_do="Connect your ad account, or share an Ads Manager export plus the video files. Skip if you've never run ads.",
          output="research/ads-audit.md"),
    Stage("competitors", "Enter your direct competitors", "input", "you", "competitor-reviews", phase="2. Research",
          what="The three to five companies prospects compare you to.",
          you_do="Name them, with each website.",
          output="research/competitors.md"),
    Stage("reviews", "Audit competitors' negative reviews: where they lose", "step", "Claude", "competitor-reviews", phase="2. Research",
          what="Automatic: one- to three-star reviews grouped into complaint themes with quotes.",
          output="research/complaints.md"),
    Stage("own-reviews", "Scrape your own reviews: where you win", "step", "Claude", "competitor-reviews", phase="2. Research",
          what="Automatic: your four- and five-star reviews grouped into win themes, in customers' own words.",
          output="research/wins.md"),
    Stage("building-blocks", "Concept building blocks", "step", "Claude", "meta-ad-concepts", phase="3. Strategy",
          what="Problems, avatars, awareness, beliefs to shift, and the offer, built from everything above.",
          output="research/building-blocks.md"),
    Stage("cp1", "Checkpoint 1: approve the building blocks", "checkpoint", "founder", phase="3. Strategy",
          what="Which avatars to build ads for, their value scores, and the offer.",
          you_do="Approve or change the recommended avatars. About 15 minutes."),
    Stage("plan", "Plan the market research", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Search terms, communities, and formats to look for, per avatar.",
          output="research/plan.md"),
    Stage("evidence", "Collect market evidence", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Keyword demand, Reddit threads, competitor ads, outlier videos, and video reviews.",
          you_do="Approve the budget for paid data calls before Claude runs them.",
          output="research/evidence.md"),
    Stage("cp2", "Checkpoint 2: review the evidence", "checkpoint", "ads expert", phase="3. Strategy",
          what="Which reference ads to learn from, which labels are wrong, and which complaints matter most.",
          you_do="Keep three to five references, fix labels, rank complaints. 20 to 30 minutes."),
    Stage("rank", "Rank angles", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Scores every angle. Buyer evidence and competitor complaints count most.",
          output="research/angles.csv"),
    Stage("concepts", "Concept matrix", "step", "Claude", "meta-ad-concepts", phase="4. Concepts",
          what="Five to 10 distinct concepts that pass the diversity test and that you can actually produce.",
          output="concepts.json"),
    Stage("cp3", "Checkpoint 3: choose what to test", "checkpoint", "ads expert + founder", must_have=True, phase="4. Concepts",
          what="Which two or three concepts to make first.",
          you_do="Pick from the recommendations. About 20 minutes."),
    Stage("assets", "Gather real assets", "input", "you", "ad-engine", phase="5. Scripts",
          what="Founder takes, client clips, screen recordings, and organic winners for each concept.",
          you_do="Fill in the asset checklist: what you have, and what you'll record.",
          output="assets.md"),
    Stage("copy", "Write hooks, scripts, and ad copy", "step", "Claude", "meta-ad-copy", phase="5. Scripts",
          what="On-camera questions, five hooks, a timed script, and five versions each of primary text, headline, and description.",
          output="scripts/"),
    Stage("lint", "Vale linter loop", "step", "Claude", "script-lint", phase="5. Scripts",
          what="Four Vale linters check every spoken and written line for AI tells. Up to three rewrite passes.",
          output="scripts/ (lint notes)"),
    Stage("cp4", "Checkpoint 4: script review", "checkpoint", "ads expert", must_have=True, phase="5. Scripts",
          what="Which scripts are ready to film.",
          you_do="Read each script aloud and approve or send back. About 15 minutes per script."),
    Stage("record", "Record with real people", "input", "you", "ad-engine", phase="6. Video",
          what="Film the approved hooks and answers. Record voice in your own words.",
          you_do="Film, then put the footage and audio in the run's footage folder.",
          output="footage/"),
    Stage("edit", "First cut", "step", "Claude", "video-edit", phase="6. Video",
          what="Claude cuts the footage to the script's timings, adds captions, and exports 9:16 and 4:5 versions.",
          output="cuts/"),
    Stage("cp5", "Checkpoint 5: cut review", "checkpoint", "ads expert", must_have=True, phase="6. Video",
          what="Which cuts are ready to launch.",
          you_do="Watch each cut with the sound off and on. Approve or list fixes."),
    Stage("launch", "Launch, one campaign per concept", "input", "you", "ad-engine", phase="7. Launch",
          what="One campaign per concept, with UGC, green screen, reply bubble, and static variations.",
          you_do="Upload the approved cuts and copy to Meta. Claude gives you names and copy."),
    Stage("cp6", "Checkpoint 6: weekly results", "checkpoint", "ads expert", phase="7. Launch",
          what="Scale, fix, or stop each concept against the audit baseline.",
          you_do="Share the weekly results, then approve the recommended actions."),
]

BY_ID = {s.id: s for s in STAGES}
PHASES = list(dict.fromkeys(s.phase for s in STAGES))


def index_of(stage_id: str) -> int:
    if stage_id not in BY_ID:
        raise KeyError(f"Unknown stage '{stage_id}'. Known: {', '.join(BY_ID)}")
    return [s.id for s in STAGES].index(stage_id)
