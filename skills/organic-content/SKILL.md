---
name: organic-content
description: Use to plan and produce organic short-form content from the same buyer research, by copying formats that already work, and to hand organic winners to Meta ads.
---

# Organic content

1. **Shared research.** Use the run's primary research (interviews and sales calls) and complaint themes.
2. **Creators to watch (human input).** The content lead names competitors and creators in nearby niches.
3. **Find outliers.** Posts with five times or more their creator's usual views. Keep links and view counts, and watch each one yourself with the `watch-video` skill.
4. **Break them down.** Hook, structure, pacing, payoff, and on-screen text for each.
5. **Checkpoint 1 (content lead).** Write `RUN/proposals/organic-cp1.json` with the formats worth copying as options, each with its examples, then `python -m engine review RUN organic-cp1`. Copy structure, never words or footage.
6. **Topics and series.** Turn buyer objections and complaint themes into a topic list, grouped into repeatable series with a set schedule.
7. **Film in batches.** The founder answers each topic's question on camera, unscripted. No AI voice.
8. **Lint.** Run `skills/script-lint` on captions and on-screen text.
9. **Checkpoint 2 (content lead).** Check the first three seconds and read captions aloud before posting.
10. **Post on schedule.** TikTok, Instagram, LinkedIn, and YouTube Shorts.
11. **Checkpoint 3 (weekly).** Find our own outliers.
12. **Hand off.** Winners get a CTA banner and go into the ads flow as ready-made assets.

Organic checkpoints use the same review pages as the ads checkpoints (`organic-cp1`, `organic-cp2`, `organic-cp3`). Save each decision file in `RUN/decisions/` for the record. The engine only enforces gates on the main ads checkpoints.
