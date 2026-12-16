# Ad engine

This repo turns buyer research into a full ad plan and filmable scripts for any brand, with human checkpoints.

## How to work here
- Start every run with `skills/ad-engine/SKILL.md`. Follow it step by step. It names the other skills to use at each stage.
- Run `python -m engine status RUN` after every step. Never pass a checkpoint without a recorded decision.
- At each checkpoint, write `RUN/proposals/<checkpoint>.json`, build the page with `python -m engine review RUN <checkpoint>`, give the user the page path, and wait for their decision file.
- Ask the production check questions before building concepts, and plan only what `RUN/production.json` allows.
- Never invent footage, people, voices, results, quotes, or reviews.
- Keep runs in `runs/` (git ignores it). Never commit customer data.

## Style for anything written
Plain, punchy American English. Oxford commas. No em dashes. No AI-sounding filler.

## Tools the research steps can use, if connected
Treg (DataForSEO keywords, Reddit, review scrapers, video files, Gemini review), Atria (ad accounts, ad library), Sandcastles (organic outliers), and Vale for the writing check. If one isn't available, say so and use the fallback in the skill.
