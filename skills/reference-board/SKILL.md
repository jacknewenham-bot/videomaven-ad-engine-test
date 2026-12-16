---
name: reference-board
description: Use after checkpoint 3 picks a concept: build a reference board of eight to 12 primary video styles (each a blend of researched videos) plus videos that are strong on one element, so the human picks one style for the AI to copy closely and any elements to borrow.
---

# Reference board

The AI copies best when it has one clear style to replicate. This stage gives the human lots of real options, then narrows to one primary style plus a few optional borrowed elements.

## 1. Pool every video from the research

Pull from: checkpoint 2 references, outlier videos, the broad competitor ad search, competitor ads in the ad library, and the brand's own winners from the ads audit. Every video on the board must have been watched (the `watch-video` skill), with its `watch.md` shot log, because the style descriptions come from those logs. Keep only videos that fit the picked concept's format and what `production.json` allows. Note each video's evidence: outlier score, hold rate, spend or run length, comments, purchases.

## 2. Build eight to 12 primary styles

Each primary style is a **blend of two or more videos**, described closely enough for the AI to copy shot by shot:
- **blend:** which video gives what (for example, video 1's opening, video 4's pacing)
- **look:** shot types, framing, camera height, light, color, setting
- **copy_closely:** shot order, cut timing, caption position, length
- **fit:** what it needs from production, and whether `production.json` covers it
- **dont_copy:** their words, footage, faces, and branding

Make the styles genuinely different from each other (setting, messenger, format, pace). Include one or two strong styles that are harder to produce, flagged with a risk, so the human sees the trade-off. Recommend one.

## 3. Find element picks

For each element (hook, script, pacing, captions, messenger, proof, call to action, sound), find two or three videos that are **strong on that one thing**, with the evidence for why. Say exactly what to borrow (the structure, not the words). Cover at least three elements.

## 4. Checkpoint 3b

1. Write `RUN/proposals/cp3b.json` from `templates/proposals/cp3b.json`, with `group` set to `primary` or the element.
2. `python -m engine style RUN --check` makes sure the board offers a real choice.
3. `python -m engine review RUN cp3b` builds the decision page: one table of primary styles (pick exactly one), then a table per element (optional, up to one each).
4. In the chat, show the primary styles first, then the element picks. Ask for one primary style, then any elements.
5. `python -m engine decide RUN cp3b --approve --picks S1,H1,CA1 --notes "why"`. It refuses zero or two primary styles, or two picks for one element, and writes `RUN/style.json`, which the VideoClaw brief uses.

Save `RUN/research/reference-board.md` with the same tables in Markdown.
