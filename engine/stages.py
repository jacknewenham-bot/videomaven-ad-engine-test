"""The ordered stages of a WMA run, with what each one asks of the user.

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
    only: tuple = ()  # who makes the video, from production.json "maker": empty means every mode


FILM, VIDEOCLAW, BOTH = "film", "videoclaw", "both"
MODES = (VIDEOCLAW, FILM, BOTH)


STAGES = [
    Stage("kickoff", "Kickoff interview", "input", "you", "ad-engine", phase="1. Kickoff",
          what="Claude asks about the brand, the offer these ads promote, customers, proof, competitors, and how you'll share ad data.",
          you_do="Answer the questions, one group at a time. About 10 minutes.",
          output="brand.md (filled in)"),
    Stage("production", "Production check: who makes the video, and what can you show?", "input", "you", "ad-engine", phase="1. Kickoff",
          what="Asked up front because it reshapes the whole plan. First: does VideoClaw make the video (no filming), do you film it, or both? Then only the questions that apply: brand assets and screenshots for VideoClaw, or people, voice, and footage if you film.",
          you_do="Answer the production questions. About 5 minutes.",
          output="production.json"),
    Stage("listening", "Open social listening", "step", "Claude", "social-listening", phase="2. Research",
          what="Searches Reddit and Google around the problem with no ICP filter, and reports which groups of people show up, including ones nobody has tried yet.",
          output="research/listening.md"),
    Stage("primary-research", "Primary research: customer interviews and sales calls", "step", "you + Claude", "customer-research", phase="2. Research",
          what="Claude analyzes customer interviews and sales calls (won, lost, and stalled) for reasons to buy, objections, and phrases.",
          you_do="Share interview transcripts or recordings, and six sales calls: two won, two lost, and two that moved forward but didn't close. Claude can give you the interview guide first.",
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
    Stage("plan", "Plan layer two: enrich known ICPs", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Search terms, communities, and formats to look for, per approved avatar.",
          output="research/plan.md"),
    Stage("evidence", "Layer two: enrich known ICPs", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Keyword demand and Reddit threads for each known ICP, a broad competitor ad search sorted by Gemini for ICP fit, outlier videos, and video reviews.",
          you_do="Approve the budget for paid data calls before Claude runs them.",
          output="research/evidence.md"),
    Stage("cp2", "Checkpoint 2: review the evidence", "checkpoint", "reviewer", phase="3. Strategy",
          what="Which reference ads to learn from, whether the AI labels are accurate enough, and which complaints matter most.",
          you_do="Flag the references worth learning from (no cap), spot-check a random sample of labels, rank complaints. 20 to 30 minutes."),
    Stage("rank", "Rank angles", "step", "Claude", "opportunity-research", phase="3. Strategy",
          what="Scores every angle the same way, with every factor shown: demand (70% Google, 30% Reddit) sets the base, then awareness stage, desire fit, and up to 1.5x for buyer evidence. Scores aren't capped at 100.",
          output="research/angles.csv"),
    Stage("concepts", "Concept matrix", "step", "Claude", "meta-ad-concepts", phase="4. Concepts",
          what="Five to 10 distinct concepts that pass the diversity test and that you can actually produce.",
          output="concepts.json"),
    Stage("shortlist", "Shortlist concepts", "step", "Claude", "choose-test", phase="5. Choose what to test",
          what="Two or three candidate concepts, each with the checkpoint 2 references that fit it and draft hook wording.",
          output="research/shortlist.md"),
    Stage("cp3", "Checkpoint 3: pick one concept to test", "checkpoint", "reviewer + founder", must_have=True, phase="5. Choose what to test",
          what="One concept to make first.",
          you_do="Pick one from the shortlist. About 20 minutes."),
    Stage("references", "Build the reference board", "step", "Claude", "reference-board", phase="5. Choose what to test",
          what="Eight to 12 real videos to copy for the picked concept, one video each, watched with every shot measured. Plus videos that are strong on one element: hook, script, pacing, captions, messenger, proof, call to action, or sound.",
          output="research/reference-board.md"),
    Stage("cp3b", "Checkpoint 3b: pick the style to copy", "checkpoint", "reviewer + founder", must_have=True, phase="5. Choose what to test",
          what="One primary video style the AI copies closely, plus any extra videos to borrow one element from.",
          you_do="Pick one primary style. Then, if you want, pick up to one video per element. About 20 minutes."),
    Stage("brief", "Write the VideoClaw brief", "step", "Claude", "choose-test", phase="5. Choose what to test",
          what="One brief VideoClaw can act on: one video concept, the primary style to copy, any element picks, the script wording, and which skill to apply.",
          output="videoclaw-brief.md"),
    Stage("assets", "Gather real assets", "input", "you", "ad-engine", phase="6. Scripts", only=(FILM, BOTH),
          what="Founder takes, client clips, screen recordings, and organic winners for each concept.",
          you_do="Fill in the asset checklist: what you have, and what you'll record.",
          output="assets.md"),
    Stage("brand-assets", "Share brand assets for VideoClaw", "input", "you", "ad-engine", phase="6. Scripts", only=(VIDEOCLAW,),
          what="Only what VideoClaw puts in the video: logo, product images, packaging, screenshots, and any existing clips. Nothing to film.",
          you_do="Drop the files in the assets folder inside your run folder (it was made when the run started). About 5 minutes.",
          output="assets.md"),
    Stage("copy", "Write hooks, scripts, and ad copy", "step", "Claude", "meta-ad-copy", phase="6. Scripts",
          what="On-camera questions, five hooks, a timed script, and five versions each of primary text, headline, and description.",
          output="scripts/"),
    Stage("lint", "Vale linter loop", "step", "Claude", "script-lint", phase="6. Scripts",
          what="Four Vale linters check every spoken and written line for AI tells. Up to three rewrite passes.",
          output="scripts/ (lint notes)"),
    Stage("cp4", "Checkpoint 4: script review", "checkpoint", "reviewer", must_have=True, phase="6. Scripts",
          what="Which scripts are approved for the video. Read each one aloud first.",
          you_do="Read each script aloud and approve or send back. About 15 minutes per script."),
    Stage("record", "Record with real people", "input", "you", "ad-engine", phase="7. Video", only=(FILM, BOTH),
          what="Film the approved hooks and answers. Record voice in your own words.",
          you_do="Film, then put the footage and audio in the run's footage folder.",
          output="footage/"),
    Stage("videoclaw", "VideoClaw makes the video", "input", "you", "choose-test", phase="7. Video", only=(VIDEOCLAW, BOTH),
          what="VideoClaw remakes the source video shot by shot from the brief: same shot count, shot lengths, framing, and caption position, with the brand's product and approved script. WMA doesn't connect to VideoClaw yet, so this step is yours.",
          you_do="Copy the brief from the hand-off page into VideoClaw with the brand assets. When the video comes back, put it in the cuts folder inside your run, or upload it in the chat.",
          output="cuts/"),
    Stage("edit", "First cut", "step", "Claude", "video-edit", phase="7. Video", only=(FILM, BOTH),
          what="Claude cuts the footage to the script's timings, adds captions, and exports 9:16 and 4:5 versions.",
          output="cuts/"),
    Stage("cp5", "Checkpoint 5: video review", "checkpoint", "reviewer", must_have=True, phase="7. Video",
          what="Which videos are ready to launch, checked side by side against the source video.",
          you_do="Watch each video next to the source, sound off and on. Approve or list fixes."),
    Stage("launch", "Launch, one campaign per concept", "input", "you", "ad-engine", phase="8. Launch",
          what="One campaign per concept, with UGC, green screen, reply bubble, and static variations.",
          you_do="Upload the approved cuts and copy to Meta. Claude gives you names and copy."),
    Stage("cp6", "Checkpoint 6: weekly results", "checkpoint", "reviewer", phase="8. Launch",
          what="Scale, fix, or stop each concept against the audit baseline.",
          you_do="Share the weekly results, then approve the recommended actions."),
]

BY_ID = {s.id: s for s in STAGES}
PHASES = list(dict.fromkeys(s.phase for s in STAGES))


def index_of(stage_id: str) -> int:
    if stage_id not in BY_ID:
        raise KeyError(f"Unknown stage '{stage_id}'. Known: {', '.join(BY_ID)}")
    return [s.id for s in STAGES].index(stage_id)
