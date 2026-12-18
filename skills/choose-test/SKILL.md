---
name: choose-test
description: Use after the concept matrix to narrow everything down to one test: shortlist two or three concepts, have the reviewer and founder pick one at checkpoint 3, then, after the style pick at checkpoint 3b, write a single brief VideoClaw can act on.
---

# Choose what to test

VideoClaw needs a narrow direction, not a pile of enriched data. This stage ends in one brief: one concept, one primary style to copy (plus any borrowed elements), the script wording, and which skill to apply.

## 1. Shortlist (step `shortlist`)

Score every concept first: `python -m engine scorecard RUN`. Six rows are measured from the run (ranked angle, buyer words, a screened reference video, can be made, distinct, fresh). Claude judges the other two, proof and hook, 0 to 4 with a one-line reason each, in `RUN/scorecard.json`; then run it again. The page (`visuals/scorecard.html`) gives each concept a total out of 100 and a verdict: 70 or more is ready for a video, 55 to 69 fix the weak rows first, below 55 don't make it yet.

From the top of the scorecard, pick two or three candidates. Where totals are close, favor, in order:
1. Closest to buying (problem or solution aware)
2. Strongest proof the brand can actually show
3. Fewest beliefs to shift
4. Easiest to produce, per `production.json`
5. Different enough from each other (different avatar, desire, or messenger)

For each candidate, list the checkpoint 2 references that fit its format and messenger, and draft the hook in buyer words. The style to copy is picked later, at checkpoint 3b, from a much wider board.

Save `RUN/research/shortlist.md` as a table: concept, why it's a candidate, the references that fit, and the draft hook.

## 2. Checkpoint 3: pick one

Write `RUN/proposals/cp3.json` from `templates/proposals/cp3.json`, with each candidate as an option, and recommend one. In the chat, show the shortlist and ask the reviewer and founder to pick **one** concept. Record it with `python -m engine decide RUN cp3 --approve --picks C1 --notes "why"`.

## 3. Pick the style (steps `references` and `cp3b`)

Use the `reference-board` skill: eight to 12 primary styles to pick one from, plus optional element picks. The decision writes `RUN/style.json`.

## 4. Write the brief (step `brief`)

Fill `RUN/brief.json` from `templates/brief.json`:
- **Concept:** the one picked, with avatar, awareness, desire, format, and messenger
- **Offer:** what this ad promotes, from kickoff
- **Style:** read from `RUN/style.json`: the one source video VideoClaw remakes, its measured shots, and any borrowed elements
- **Remake map (`remake`):** one row per shot of the source video, in order. For each: what our version shows, its on-screen text, and the line said. The script's lines go into these shots, so timing and framing come from the source and nothing is guessed. If the script has more lines than the source has shots, cut lines, don't add shots.
- **Script wording:** the hook and the key lines, in buyer words, plus the call to action
- **Skill to apply:** `meta-ad-concepts` if the concept still needs shaping, or `meta-ad-copy` if it's set and needs the script and copy written
- Proof to show, production notes, and target length

Then `python -m engine brief RUN RUN/brief.json`. It refuses a brief with more than one concept or primary style, two picks for one element, a missing hook, or a remake map that doesn't have one row per source shot. When VideoClaw makes the video, the brief says nothing is filmed. Give the user `RUN/videoclaw-brief.md`: that's the hand-off.

More concepts can be tested later by running this stage again.
