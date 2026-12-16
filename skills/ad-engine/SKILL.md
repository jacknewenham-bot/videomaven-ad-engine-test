---
name: ad-engine
description: Use to run the full ad process for any brand, from buyer research to a finished plan and filmable scripts for Meta ads and organic content, with a human checkpoint and visual decision page at every gate.
---

# Ad engine

Run this for any brand, product, or service. It ends with a complete plan (`plan.md`) and a filmable script for every chosen concept. It never skips a checkpoint, and it never invents footage, results, quotes, or proof.

All commands run from the repo root. `RUN` is the run folder, for example `runs/acme-2027-01`.

## 0. Start

0. Run `python -m engine doctor`. Tell the user about any FAIL or WARN item and its fallback before starting.
1. Fill in `templates/brand-brief.md` with the user, or from their site and notes, and save it as `RUN/brand.md`. Ask only for what you can't find. Mark anything unconfirmed.
2. `python -m engine init RUN --brand "Name" --offer "The offer" --market US` (creates `RUN/brand.md`, `RUN/production.json`, and the folders; skip step 1's save if init made brand.md, and fill that file instead).
3. Check `python -m engine status RUN` after every step. It tells you what's next and blocks anything past an unapproved checkpoint.

## 1. Research inputs

Follow `skills/customer-research` for `primary-research`: customer interviews plus sales call recordings of three kinds: won, lost, and stalled (moved forward but didn't buy), analyzed together. Save `RUN/research/primary-research.md`, then mark `primary-research` done.

Then follow `skills/own-ads-audit` for `ads-audit`. Ask for ad data at kickoff, best option first: connect the ad account (Atria or Business Manager analyst access), else an Ads Manager export plus video files (`templates/ads-export-checklist.md`), with an Ad Library link only as an extra. Run `python -m engine audit RUN/research/ads-export.csv --out RUN/research/ads-audit.md`, watch and tag winners and losers, and record the baseline. If they've never run ads, mark it done with "no ads".

Then follow `skills/competitor-reviews`:

- `competitors`: the user enters three to five direct competitors. Never guess these. Save `RUN/research/competitors.md`.
- `reviews` (automatic): audit competitors' one- to three-star reviews into `RUN/research/reviews.csv`, then `python -m engine themes RUN/research/reviews.csv --out RUN/research/complaints.md`. This shows where they lose.
- `own-reviews` (automatic): scrape the brand's own reviews into `RUN/research/own-reviews.csv`, then `python -m engine themes RUN/research/own-reviews.csv --positive --out RUN/research/wins.md`. This shows where the brand wins, in customers' own words.

Then run `skills/meta-ad-concepts` steps 1 and 2 on everything above, including what the audit says won, lost, and is missing. Save `RUN/research/building-blocks.md` and mark `building-blocks` done.

## 2. Checkpoint 1: founder approves the building blocks

Write `RUN/proposals/cp1.json`, starting from `templates/proposals/cp1.json` (every checkpoint has a starter file there). Options are the avatars, each with its problem, awareness, value score (1 to 5), and the evidence behind it. Recommend the ones with the strongest buyer evidence. Then:

`python -m engine review RUN cp1`

Give the user the page path. They tick choices, add a reason, and download a decision file. Record it with `python -m engine decide RUN cp1 decision.json`. If sent back, fix what the reason says and repeat.

## 3. Evidence and ranking

Follow `skills/opportunity-research` for `plan`, `evidence`, and `rank`.

Before ranking, write `RUN/proposals/cp2.json` with the reference ads and videos, complaint themes, and keywords as options. Run checkpoint 2 the same way. The ads expert keeps three to five references and ranks complaints.

## 3b. Production check (human input)

Before any concept is built, ask the founder what they can actually produce. Run `python -m engine production` for the questions:

- Will anyone appear on camera? Who?
- Can someone record voiceovers in their own voice? Is an AI voice ever acceptable?
- Can they screen-record the product or work? Share screenshots?
- What footage already exists? Client clips or quotes with permission?
- Are AI visuals allowed (none, B-roll only, yes)? Statics and carousels?
- How much filming time per batch?

Save the answers as `RUN/production.json` (start from `templates/production-profile.json`) and mark `production` done. Then print the limits with `python -m engine production RUN/production.json` and follow them for every later step: concepts, assets, and scripts. If nobody can be on camera, plan screen recordings, screenshots, existing footage, text-led video, and statics instead.

After ranking and the production check, run `skills/meta-ad-concepts` steps 3 to 5 to build `RUN/concepts.json` (five to 10 concepts). Run `python -m engine diversity RUN/concepts.json` and fix every gap or variation it reports. Run `python -m engine feasible RUN/concepts.json RUN/production.json` and replace any concept whose format the brand can't produce. Mark `concepts` done.

## 4. Checkpoint 3 (must have): choose what to test

Write `RUN/proposals/cp3.json`: each concept is an option with its avatar, desire, awareness, format, messenger, proof, and score. Recommend two or three: closest to buying, strongest proof, fewest beliefs to shift. Run the review page and record the decision. Only the picked concepts go forward.

## 5. Assets, scripts, and the writing check

1. `assets`: for each picked concept, fill `templates/asset-checklist.md` with what exists. Missing assets are recorded by people or the shot is dropped. Save `RUN/assets.md`.
2. `copy`: follow `skills/meta-ad-copy` within the production limits, and write one file per concept at `RUN/scripts/<concept-id>.md` using `templates/script.md`. Write the founder's on-camera questions first, then shape the script from how real people talk.
3. `lint`: follow `skills/script-lint`. Run `python -m engine lint RUN/scripts/<id>.md`, rewrite flagged lines, and repeat up to three passes.

## 6. Checkpoint 4 (must have): expert review

Write `RUN/proposals/cp4.json` with one option per script, showing hooks, length, remaining lint alerts, and proof used. Run the review page. The expert approves scripts to film or sends them back with reasons.

## 7. Record, launch, and learn

- `record`: people film and edit. AI only for captions and cuts. Lint the final transcript.
- `launch`: one campaign per concept, with UGC, green screen, reply bubble, and static variations.
- `cp5`: weekly, write `RUN/proposals/cp5.json` with results per concept against the audit baseline (hook rate, hold rate, cost per lead) and recommendations to scale, iterate, or stop. Record the decision.

## 8. Deliver

`python -m engine export RUN` assembles `RUN/plan.md`: decisions, brand brief, building blocks, complaints, the concept matrix, and every script. Give the user plan.md and the scripts.

## Organic content

Use the same research. Follow `skills/organic-content` for the organic flow, and send organic winners back into step 5 as ready-made assets.

## Rules

- Never pass a checkpoint without a recorded decision. The engine enforces this.
- Never plan a shot, voice, or person the production profile doesn't allow.
- Every option on a decision page shows its evidence. No evidence, no recommendation.
- Write in plain, punchy American English with Oxford commas, and no em dashes.
- Keep private customer data and recordings out of any public repo. Runs live in `runs/`, which git ignores.
