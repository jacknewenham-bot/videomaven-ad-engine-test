---
name: choose-test
description: Use after the concept matrix to narrow everything down to one test: shortlist two or three concepts, match each to one reference asset, have the expert and founder pick one at checkpoint 3, then write a single brief VideoClaw can act on.
---

# Choose what to test

VideoClaw needs a narrow direction, not a pile of enriched data. This stage ends in one brief: one concept, one reference asset, the script wording, and which skill to apply.

## 1. Shortlist (step `shortlist`)

From `RUN/concepts.json`, pick two or three candidates. Favor, in order:
1. Closest to buying (problem or solution aware)
2. Strongest proof the brand can actually show
3. Fewest beliefs to shift
4. Easiest to produce, per `production.json`
5. Different enough from each other (different avatar, desire, or messenger)

For each candidate, match **one** reference asset from the checkpoint 2 references: the ad or video whose format, hook, and messenger fit best. Say what to model (structure, pacing, opening) and what not to copy (words, footage, branding). Draft the hook in buyer words.

Save `RUN/research/shortlist.md` as a table: concept, why it's a candidate, the reference link, what to model, and the draft hook.

## 2. Checkpoint 3: pick one

Write `RUN/proposals/cp3.json` from `templates/proposals/cp3.json`, with each candidate as an option, and recommend one. In the chat, show the shortlist and ask the expert and founder to pick **one** concept and its reference. Record it with `python -m engine decide RUN cp3 --approve --picks C1 --notes "why"`.

## 3. Write the brief (step `brief`)

Fill `RUN/brief.json` from `templates/brief.json`:
- **Concept:** the one picked, with avatar, awareness, desire, format, and messenger
- **Offer:** what this ad promotes, from kickoff
- **Reference:** the one asset to model, what to model, and what not to copy
- **Script wording:** the hook and the key lines, in buyer words, plus the call to action
- **Skill to apply:** `meta-ad-concepts` if the concept still needs shaping, or `meta-ad-copy` if it's set and needs the script and copy written
- Proof to show, production notes, and target length

Then `python -m engine brief RUN RUN/brief.json`. It refuses a brief with more than one concept or reference, or a missing hook. Give the user `RUN/videoclaw-brief.md`: that's the hand-off.

More concepts can be tested later by running this stage again.
