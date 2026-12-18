---
name: reference-board
description: Use after checkpoint 3 picks a concept: build a reference board of eight to 12 real videos to copy (each watched, with its shots measured), plus videos strong on one element, so the human picks the one video VideoClaw remakes shot for shot.
---

**Every option plays on the page.** Each primary style and element pick names a watched video: set `"watch": "<research/watch id>"` on the option (or make sure its first `sources` URL is the `source` in that video's findings.json). The decision page then shows the player in the card, so the person watches before they pick. `python -m engine style RUN --check` fails any primary without one.

# Reference board

The AI copies best when it has **one real video** to remake, shot for shot. Blends and descriptions leave it guessing, and guessing is what makes the output weak. This stage gives the human lots of real videos to choose from, then narrows to one.

## 1. Pool every video from the research

Pull from: checkpoint 2 references, outlier videos, the broad competitor ad search, competitor ads in the ad library, and the brand's own winners from the ads audit. Every video on the board must have been watched (the `watch-video` skill), with its `watch.md` shot log, because the style descriptions come from those logs. Keep only videos that fit the picked concept's format and what `production.json` allows. Note each video's evidence: outlier score, hold rate, spend or run length, comments, purchases.

## 2. Pick eight to 12 videos to copy

Each primary style is **exactly one source video**, never a blend. For each:

1. Watch it: `python -m engine watch VIDEO --out RUN/research/watch/<id>`.
2. Fill `shots.json`: the start and length of every shot are already measured from the real cuts. Add the framing, what's on screen, the on-screen text, and what's said.
3. Put those shots in the option's `shots`, and the one link in `sources`.
4. Add the fields:
   - **look:** shot types, framing, camera height, light, color, setting
   - **copy_closely:** shot order, cut timing, camera movement, caption position, length
   - **fit:** what VideoClaw (or a shoot) needs, and whether `production.json` covers it
   - **dont_copy:** their words, footage, faces, and branding

Make the 8 to 12 genuinely different from each other (setting, messenger, format, pace). Include one or two strong videos that are harder to produce, flagged with a risk, so the human sees the trade-off. Recommend one.

## 3. Find element picks

For each element (hook, script, pacing, captions, messenger, proof, call to action, sound), find two or three videos that are **strong on that one thing**, with the evidence for why. Say exactly what to borrow (the structure, not the words). Cover at least three elements. A borrow changes one element inside the source's shots, never the shots themselves, and the human can pick at most two.

## 4. Checkpoint 3b

1. Write `RUN/proposals/cp3b.json` from `templates/proposals/cp3b.json`, with `group` set to `primary` or the element.
2. `python -m engine style RUN --check` makes sure the board offers a real choice, and that every primary style is one watched video with its shots.
3. `python -m engine review RUN cp3b` builds the decision page: cards for the videos to copy (pick exactly one), then a table per element (optional, at most two borrows in total).
4. In the chat, show the primary styles first, then the element picks. Ask for the one video to copy, then any borrows.
5. `python -m engine decide RUN cp3b --approve --picks S1,H1,CA1 --notes "why"`. It refuses zero or two primary styles, two picks for one element, or more than two borrows, and writes `RUN/style.json`, which the VideoClaw brief uses.

Save `RUN/research/reference-board.md` with the same tables in Markdown.
