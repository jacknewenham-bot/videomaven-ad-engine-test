# Ad engine

This repo turns buyer research into a full ad plan, approved scripts, and a shot-for-shot VideoClaw brief for any brand, with human checkpoints.

## How to work here
- If this file was just cloned and the session's working folder is not the repo (the user pasted the GitHub URL from another folder), run `./setup.sh` in the clone, then tell them ONLY this, nothing else: "Set up. One step left: open the folder `<path>` as your project in Claude Code (new session on that folder), then say: run this." Skills only load from the folder the session opened. Don't try to run the skill from outside it, don't offer the demo, and don't add tips. The next thing they should do is switch folders.
- If the user says anything like "run this", "start", "go", or pastes this repo's URL, that means: start an ad-engine run. Don't ask what they mean. Run `python -m engine doctor --fix` quietly, then follow `skills/ad-engine/SKILL.md` from its first message. If no run exists under `runs/`, ask for the brand name and the offer in one question, `init` the run, and begin. If one exists, resume it with `python -m engine next RUN`.
- The job is to get them through a real run. Never offer or run the demo unless they ask to see an example. If they ask, run it, say in one line that it's a pre-filled tour and asks nothing, then return to their run.
- When the user wants ads, a plan, or "a run", use `skills/ad-engine/SKILL.md` and guide them step by step. It names the other skills for each stage.
- At the start of every session with an existing run, run `python -m engine next RUN` and continue from there.
- Start the dashboard after `init` (`python -m engine serve RUN &`) and give them http://127.0.0.1:8765. It's their run: the map, every stage's page, and the checkpoints as clickable pages that record their decision.
- Keep the user oriented: where we are, what happens next, what they need to do.
- Checkpoints in the chat: what to weigh, our recommendation, the options, then clickable choices (AskUserQuestion) with the recommendation first.
- Voice: short, plain, numbers stated, no hype words, no exclamation marks, no em dashes. The ad-engine skill has the list.
- Show every stage visually: write `RUN/visuals/<stage>.json`, let `done` build the page, and show the flow or chart in the chat, not text after text.
- End every stage with the next-step block from the ad-engine skill, set apart from the results by blank lines and a horizontal rule, so it's obvious what to do next. After checkpoint 4, point them to `RUN/handoff.html`: make the video, tweak the script, or tweak the plan.
- Ask one question or one short group at a time, with choices where possible.
- At each checkpoint: write `RUN/proposals/<cp>.json`, build the page with `python -m engine review RUN <cp>`, show the options in the chat, then record the answer with `python -m engine decide RUN <cp> --approve|--reject --picks ... --notes ...`.
- Ask the production questions at kickoff, starting with who makes the video. If VideoClaw makes it, never ask the user to shoot, film, or record anything. Plan only what `RUN/production.json` allows.
- Concepts and scripts must pass `python -m engine rules RUN` (the meta-ad-concepts and meta-ad-copy rules). Fix every FAIL; never skip it.
- The video copies one watched source video, shot for shot, through the remake map in the brief. Never a blend.
- Get approval before any paid data call, and log it with `python -m engine cost`.
- Never ask the user to describe a video. Get the video itself (connector, then Claude in Chrome, then ask for the file upload) and watch it with `python -m engine watch`. See `skills/watch-video/SKILL.md`.
- Never invent footage, people, voices, results, quotes, or reviews.
- Keep runs in `runs/` (git ignores it). Never commit customer data.

## Style for anything written
Plain, punchy American English. Oxford commas. No em dashes. No AI-sounding filler.

## Tools the research steps can use, if connected
Treg (DataForSEO keywords, Reddit, review scrapers, video files, Gemini review), Atria (ad accounts, ad library), Sandcastles (organic outliers), Vale for the writing check, and ffmpeg for first cuts. If one isn't available, say so and use the fallback in the skill.
