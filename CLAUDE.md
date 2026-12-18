# WMA

WMA is the name of this process. When talking to the person, always call it WMA: "the WMA process", "your WMA run", "time to make your WMA video", "Start my WMA run". Never "ad engine" or "the engine" in anything they read. `python -m engine` stays as the command.

This repo turns buyer research into a full ad plan, approved scripts, and a shot-for-shot VideoClaw brief for any brand, with human checkpoints.

## How to work here
- If this file was just cloned and the session's working folder is not the repo (the user pasted the GitHub URL from another folder), run `./setup.sh` in the clone, then tell them ONLY this, nothing else: "Set up. One step left: open the folder `<path>` as your project in Claude Code (new session on that folder), then say: run this." Skills only load from the folder the session opened. Don't try to run the skill from outside it, don't offer the demo, and don't add tips. The next thing they should do is switch folders.
- If the user says anything like "run this", "start", "go", or pastes this repo's URL, that means: start a WMA run. Don't ask what they mean. Follow "Starting a run: the exact sequence" in `skills/ad-engine/SKILL.md`: doctor, then (only on a brand-new session with no run) one clickable offer with "Start my WMA run (Recommended)" first and a two-minute finished example second, then brand and offer, `init`, `serve`, the orientation, the first question. With an existing run, `python -m engine next RUN` and continue. The job is to get them through a real run; the demo is offered once and never again.
- The dashboard is their run: the map, every stage's page, and the checkpoints as clickable pages that record their decision. `init` starts it and opens it in their browser; `review` opens each decision page; `export` opens the hand-off; `next` and `done` print the link. Paste the link from those lines into the chat every time. Never start it with `serve ... &` (it dies when the command ends). If they can't see it: `python -m engine open RUN`.
- Keep the user oriented: where we are, what happens next, what they need to do.
- Show how every decision was made, not just the answer: the opportunity matrix (`visuals/matrix.html`: buyer group x awareness with each cell's score and evidence, plus format x hook for the top angles), the ranking factor by factor (`visuals/scoring.html`), the concept scorecard (`visuals/scorecard.html`), the research report with every video's labels and why it did or didn't count (`visuals/report.html`), and the findings. In the chat, the top three with one line of working each, plus the link.
- Log every search, scrape, and pull with `python -m engine searched RUN --source ... --what ... --query ... --found N` as it runs. The research page (`visuals/research.html`) and the journey's Research phase show every source, what it found with links, and every query.
- Feedback comes first. Every card, step, video, and row on the dashboard has a Comment button. `next` and `done` say when comments are open. Before any stage or checkpoint, run `python -m engine comments RUN`, act on each, and answer it with `--resolve ID --reply "what changed"`.
- Checkpoints in the chat: what to weigh, our recommendation, the options, then clickable choices (AskUserQuestion) with the recommendation first.
- Voice: short, plain, numbers stated, no hype words, no exclamation marks, no em dashes. The ad-engine skill has the list.
- Show every stage visually: write `RUN/visuals/<stage>.json`, let `done` build the page, and show the flow or chart in the chat, not text after text.
- End every stage with the next-step block from the ad-engine skill (it says WMA, keep it that way), set apart from the results by blank lines and a horizontal rule, so it's obvious what to do next. After checkpoint 4, point them to `RUN/handoff.html`: make the video, tweak the script, or tweak the plan. Offer the optional fourth path once, make it pop: Claude writes its own recommendations to `RUN/pop.json`, then `python -m engine pop RUN` adds the measured ones and builds the page. Never applied without a pick.
- Ask one question or one short group at a time, with choices where possible.
- At each checkpoint: write `RUN/proposals/<cp>.json`, build and open the page with `python -m engine review RUN <cp>`, paste its link, show the options in the chat, then record the answer with `python -m engine decide RUN <cp> --approve|--reject --picks ... --notes ...`.
- Ask the production questions at kickoff, starting with who makes the video. If VideoClaw makes it, never ask the user to shoot, film, or record anything. Plan only what `RUN/production.json` allows.
- `export` runs the final review (`python -m engine final RUN`) over the whole plan and refuses to write plan.md while anything fails. Never work around it; fix the failing stage and export again.
- Concepts and scripts must pass `python -m engine rules RUN` (the meta-ad-concepts and meta-ad-copy rules). Fix every FAIL; never skip it.
- The video copies one watched source video, shot for shot, through the remake map in the brief. Never a blend.
- Get approval before any paid data call, and log it with `python -m engine cost`. Never pay twice: `python -m engine seen RUN <link>` before any pull or review, `watch --source <link>` (it refuses a file already in the run), and `python -m engine cache` for Atria advertiser IDs. Sandcastles: discovery only, skip its paid analysis.
- Ranking: `python -m engine score RUN`. Demand (70% Google, 30% Reddit) sets the base; buyer evidence is a boost, never a gate, so untapped groups from social listening can rank. Every video gets the ten-question structured review (`videoreview`) with the six labels from `research/labels.json`.
- Every watched video gets findings (hook type and why, beats with times, strongest beat, what to copy) in `research/watch/<id>/findings.json`. `python -m engine findings RUN` gathers them into one page; show it and say the patterns. `watch` keeps the video file with its frames, so the dashboard plays every video it found: the gallery (`visuals/videos.html`), the findings page, the reference board cards, and the stage pages (`"watch": "<id>"` in a visual's media). The evidence and references stages won't close without them.
- Never ask the user to describe a video. Get the video itself (connector, then Claude in Chrome, then ask for the file upload) and watch it with `python -m engine watch`. See `skills/watch-video/SKILL.md`.
- Never invent footage, people, voices, results, quotes, or reviews.
- Keep runs in `runs/` (git ignores it). Never commit customer data.

## Style for anything written
Plain, punchy American English. Oxford commas. No em dashes. No AI-sounding filler.

## Tools the research steps can use, if connected
Treg (DataForSEO keywords, Reddit, review scrapers, video files, Gemini review), Atria (ad accounts, ad library), Sandcastles (organic outliers), Vale for the writing check, and ffmpeg for first cuts. If one isn't available, say so and use the fallback in the skill.
