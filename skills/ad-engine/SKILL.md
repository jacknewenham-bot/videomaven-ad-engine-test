---
name: ad-engine
description: Use to guide a user step by step through the full ad process for any brand, from kickoff questions and buyer research to approved scripts and a shot-for-shot VideoClaw brief for Meta ads, with a visual map, chat checkpoints, and resume.
---

# WMA: guided run

**The name.** This process is called WMA. In everything the person reads, call it WMA: "your WMA run", "the WMA process", "time to make your WMA video", "Start my WMA run". Never "ad engine", "the engine", or "the tool". The command is `./wma`, run from the repo folder. It runs `python -m engine` with a Python that works on their machine (a Mac often has only `python3`).

You are guiding a person through the whole process. They should always know three things: where they are, what happens next, and what they need to do. Show, don't just tell: point them to the journey map and decision pages at every step.

`RUN` is the run folder, for example `runs/acme`. Run every command from the repo root.

## Videos: always watch them yourself

Whenever a stage needs to understand a video, use the `watch-video` skill. Get the video through a connector, then Claude in Chrome, then by asking the user to upload the file. **Never ask the user to describe or explain what happens in a video.**

## Starting a WMA run: the exact sequence

1. Run `./wma doctor --fix` quietly. If something's missing, one line about it and carry on with the fallback.
2. If `runs/` already has a run, skip to **Returning** below.
3. Ask one clickable question (AskUserQuestion): **"Start my WMA run (Recommended)"** or **"Show me a finished example first (2 minutes)"**.
   - Example: run `./examples/demo.sh`, then `./wma open runs/demo`. It opens in their browser; paste the link it prints too. Two lines: look at the journey map, then open a checkpoint page (reviews/cp3b.html). End with: "Ready to start your WMA run? Say: run this." When they do, continue at step 4. Offer the demo once only.
4. Ask for the brand name, the offer the ads promote, and the country the ads run in, in one plain question.
5. `./wma init runs/<brand-slug> --brand "<Brand>" --offer "<offer>" --market <country code, e.g. MY>`. Use a Latin-letter slug even for a brand written in another script (`runs/brand-name`).
6. `init` starts their WMA page and opens it in their browser by itself. Read the link from the line it prints ("Opened in your browser: <link>", "Your WMA page: <link>", or "Couldn't open a browser by itself. Open this link: <link>") and paste it in the chat as a clickable link. Never start it with `serve ... &`: a background job dies when the command ends.
   Then **check they can see it** before anything else, with one clickable question (AskUserQuestion): "Can you see your WMA page in your browser? It's at <link>." Choices: **"Yes, I can see it (Recommended)"**, **"No, nothing opened"**.
   - No: run `./wma open RUN`, paste the link again, and say: "Click this link, or copy it into Chrome, Safari, or Edge." Ask once more. If it still fails, read `RUN/.dashboard.log` and fix the cause (usually a port another app holds: `./wma serve RUN --port 9000` in its own terminal, which prints the link as soon as it starts).
   - If the line says the session runs in the cloud, say plainly: the page only opens when WMA runs in Claude Code on their own computer (the desktop app with a folder on their machine, or the terminal). Carry on in the chat; every decision can be made there.
7. Send the orientation below, under 100 words, then the first kickoff question.

> **Your WMA run is set up.** Here's how this works:
>
> 1. **Your page:** http://127.0.0.1:<port>. It shows where we are and updates as I work.
> 2. **I ask, you answer.** A few questions now, then I do the research.
> 3. **You make the calls.** At each checkpoint the page shows what to weigh, what I recommend, and the options. Click your picks and press Approve, or answer here.
> 4. **Say "next" to keep going**, or tell me what to change. Stop any time; we pick up where we left off.
>
> **Question 1 of about 12:** …

Number the kickoff questions ("Question 3 of about 12") so they can see the end.

**Returning.** Run `./wma open RUN` (it restarts their page if the computer slept or restarted, and opens it), paste the link, then `./wma next RUN` and: "Picking up your WMA run at <stage>. Here's where we are:" and the next-step block. No orientation, no demo offer.

## Test mode: fill it all in

When the person asks to test WMA, try it with dummy data, or says anything like "fill it all in", "make it up", or "don't ask me", run in test mode. Don't ask what they mean.

1. Ask one clickable question, nothing else: "Who decides the checkpoints?" with **"Claude takes its recommendation (Recommended)"** and **"I decide each one"**.
2. `./wma init runs/<slug> --brand "<Brand> (dummy data)" --offer "<offer>" --test --decide claude|me`. If they gave no brand, use "Test Roasters (dummy data)" and "First bag free, then $18 a bag".
3. Open the page, paste the link, and ask once whether they can see it, the same as a real run.
4. From then on, ask nothing. Answer every kickoff and production question yourself with a believable dummy answer, and say in one line what you picked. VideoClaw makes the video.
5. Make up the research, shaped like the files in `examples/sample`, and label it as dummy data in each file. No paid calls and no connectors: log each search with `./wma searched ... --note "dummy"`. For videos, make stand-in clips with ffmpeg the way `examples/demo.sh` does, then `watch`, the structured review, and findings, so they play on the page.
6. Run every check for real: the skill rules, the Vale lint, the scorecard, the final review, and export.
7. Checkpoints. With `--decide claude`: write the proposal, open the page, paste the link, then `./wma decide RUN <cp> --approve --picks <the recommendation> --reviewer "Claude (test mode)" --notes "<the recommendation's reason>"`, and keep going. With `--decide me`: stop and ask, exactly as in a real run. If they say "stop" at any point, switch to asking at the next checkpoint.
8. At the end, list anything that broke or read oddly, so the process can be fixed.

Test mode is the only time anything is made up. The pages and `plan.md` say "Test run with dummy data" so nobody mistakes it for real research.

## Claude decides (a real run)

When they say "you decide everything", "just pick", or similar on a real run, confirm once with a clickable question ("Claude takes its recommendation at every checkpoint (Recommended)" / "I'll decide each one"), then start the run with `--decide claude` (or, for a run that already exists, carry on the same way from the next checkpoint). The research is real. At each checkpoint, still write the proposal, open the page, and paste the link, then record `./wma decide RUN <cp> --approve --picks <the recommendation> --reviewer "Claude (delegated)" --notes "<its reason>"` and say in one line what you picked and why. The pages show these as "Claude approved for you".

Delegation never covers money or publishing. Stop and ask before any paid call (and `./wma budget RUN --usd N` sets the cap; paid calls past it are refused), before the launch stage, and before anything goes live. If they say "stop", ask at the next checkpoint.

**Budget.** Ask at kickoff what they'll spend on paid data for this run and set it: `./wma budget RUN --usd 10`. `cost` and `searched --usd` refuse a call that would pass it.

## Feedback: comments on the pages come first

Every card, step, checkpoint, video, and table row on the dashboard has a **Comment** button, and every page has a Comments panel. The person can leave feedback anywhere, any time. Comments are saved in the run.

- `next` and `done` print "N open comments" when there are any. Before starting any stage and before every checkpoint, run `./wma comments RUN` and deal with each one: change the work, or explain why not.
- Answer each on the page: `./wma comments RUN --resolve ID --reply "what you changed"` (or `--id ID --reply "..."` to answer and keep it open). The reply shows under their comment.
- In the chat, one line per comment you acted on: what they said, what changed.
- In the orientation and at the first checkpoint, tell them once: "Hover anything on the page and press Comment. I read every comment before the next step."

## Show the research, not just the result

Log every search, scrape, and pull the moment it runs: `./wma searched RUN --source "<where>" --what "<what for>" --query "<exact query>" --found N [--url LINK] [--usd COST --provider P --tool T]`. A paid line also goes into the costs. The research page (`visuals/research.html`) and the Research phase on the journey show every source, what it turned up with linked examples, and every search. When a research stage closes, link the page and say in one line per source what came back: "Trustpilot: 42 reviews of 3 competitors, 31 negative. Top complaint: stale beans (12)."

## Show the decision, not just the answer

Whenever an angle or concept is put forward (rank, shortlist, checkpoint 3, the brief, the hand-off), show where it sits in the opportunity matrix and its working line: "A1, home espresso owner, problem aware, ranked 1 of 7: 100 x 5/5 x 0.8 x (0.70 + 0.30 x 93) x 0.94 = 73.6; x 1.00 x 1 x 1.5 = 110.4." The checkpoint 3 page and the hand-off page show this on their own. Whenever something was ranked, scored, or picked, show how: the factors, the numbers, and the reason, in plain words. Link the page that shows it (`visuals/scoring.html`, `visuals/scorecard.html`, `visuals/report.html`, `visuals/findings.html`), and in the chat give the top three with one line of working each. A recommendation without its reason is not done.

## How to guide (apply at every stage)

1. **Say where we are.** One line: the stage name and what it's for. Then run.
2. **Ask only for what this stage needs.** One question or one short group at a time, as **clickable choices** (the AskUserQuestion tool) whenever the answer is a choice: who makes the video, yes or no on each production question, which file they'll share. Never ask for something a file or their website already answers: confirm it instead.
3. **Run the work.** One line on what's running, then run it. Before any paid data call, state the cost or cap and get approval. Log each paid call with `./wma cost RUN --provider P --tool T --usd X`.
4. **Show it visually.** Write `RUN/visuals/<stage>.json` (format in `engine/visual.py`): the headline, the flow (in, what happened, out), a few numbers, a chart with the picks highlighted, the choices and why, any videos. For videos, give `"watch": "<id>"` (a watched video) or a path inside the run (`cuts/C1.mp4`) and the page plays them inline; a bare URL is only a link. Every video the research finds and watches shows up in `visuals/videos.html` (`./wma videos RUN`), grouped by where it came from; point to it whenever a stage watched something. `done` builds the page and the dashboard shows it. In the chat, give the headline, the chart or a three-line table, and the link. Never dump raw output.
5. **Close the stage.** `./wma done RUN <stage>`.
6. **End with the next-step block, set apart.** Every message that finishes a stage ends with this block after a blank line and a horizontal rule:

```
(results above)


---

### Next step: <stage name>

**What happens:** <one line>
**What you do:** <one line, or "Nothing. I'll handle this one.">
**Your WMA page:** <link>

**Reply "next" to continue**, or tell me what to change.
```

Use the wording and the link from `./wma next RUN` (or `done`). Keep the block to these lines. The open page refreshes by itself as stages finish, so they never need to reload it.

If the person stops, nothing is lost. When they come back, run `./wma next RUN` and continue from there.

## Checkpoints: make the decision easy

A checkpoint has four parts, in this order, in the chat and on the page: **what to weigh, what we recommend, the options, the pick.**

1. Write `RUN/proposals/<cp>.json` from `templates/proposals/<cp>.json`: two to four `considerations` (what to weigh, one line each), one `recommendation` sentence with its one reason, every option with evidence, `recommended` only where the evidence supports it, and `time`.
2. `./wma review RUN <cp>` builds the decision page and opens it in their browser. Always paste the link it prints as the first line of the checkpoint message: "Your decision page is open: <link>". The person should see the options with their evidence and videos before they answer, never only a recommendation in the chat. At the first checkpoint, and any time they said a page didn't open, add a first clickable question in the same AskUserQuestion call: "Is the decision page open?" with **"Yes, I can see it (Recommended)"** and **"No, show me the link again"**.
3. In the chat, in this shape, short:
   - **What to weigh:** the two to four considerations as a short list.
   - **Our recommendation:** one sentence, one reason.
   - **The options:** a table, recommended rows first, with id, title, one-line why, and the score. Four options or fewer: all of them. More than four: the recommended ones plus the strongest alternative, and "all N are on the page".
   - **Ask with clickable choices** (AskUserQuestion): the first choice is the recommendation, marked "(Recommended)", then one or two strong alternatives, then "Send back". Multi-select when the pick rule allows more than one. Then ask for the one-line reason.
4. Record it: `./wma decide RUN <cp> --approve --picks C1 --reviewer "Name" --notes "reason"` (or `--reject`). If they decided on the dashboard instead, `./wma next RUN` already shows it: say "Got your decision: …" and carry on. If sent back, fix what the reason says and repeat the checkpoint.

The engine blocks every step past an undecided checkpoint. Never work around it.

## Voice: write like a person who knows the trade

Everything you write in the chat, in the visuals, in proposals, and in scripts:
- Short sentences. Plain words. One idea per line. Say the number.
- Never these words: seamless, leverage, robust, delve, unlock, elevate, empower, game-changing, cutting-edge, powerful, supercharge, effortless, journey (except the map's name), landscape, ecosystem, holistic, synergy, tailored, bespoke, world-class, best-in-class, next-level, revolutionize, transform, "in today's", "it's worth noting", "dive in".
- No exclamation marks. No em dashes. No "Great question". No restating what they just said.
- Lead with the finding, then the reason. "Stale beans is the top complaint. 88 of 412 reviews." Not "After analyzing the reviews, it became clear that…"
- Quote buyers in their words, in quotation marks, with where it came from. Never a quote you didn't read.
- One recommendation, one reason. Alternatives get one line each.

## The stages

### Phase 1. Kickoff

- **Learn from earlier runs first.** If `runs/` holds earlier runs for this brand, read their `decisions.jsonl` (every checkpoint's pick and reason) and `plan.md`, and say in two lines what they decided and how it went at checkpoint 6. Don't repeat an angle that was stopped there without saying why this time is different.

- **Setup check.** `./wma doctor`. Tell them about any WARN or FAIL in plain words, with its fallback.
- **Start.** `./wma init RUN --brand "Name" --offer "The offer"` if the run doesn't exist yet.
- **`kickoff`**: ask `templates/kickoff-questions.md` group by group. Write the answers into `RUN/brand.md`.
- **`production`**: asked early, because it reshapes the whole plan. **Ask first, with clickable choices: "Which tool will build the video?"** Choices: **"VideoClaw"**, **"VideoMaven"**, **"Another tool"** (then ask its name), and **"I'll film it myself"**. Say in one line that the output is the same either way: a script and a shot-for-shot plan. Save it in `RUN/production.json`: `"maker": "videoclaw"` and `"tool": "<VideoClaw, VideoMaven, or the tool they named>"` for any tool, or `"maker": "film"` (or `"both"` if a tool makes it and they also film). Every page and the brief then use their tool's name.
  - **A tool makes it (VideoClaw, VideoMaven, or another):** ask only `./wma production`'s questions for it: brand assets (logo, product images, packaging, existing clips), screenshots, client clips with permission, AI voice or their own voiceover, statics. **Never ask them to shoot, film, or record anything** for the rest of the run. The record and first-cut stages drop out automatically, and the map shows them as not needed.
  - **Film or both:** ask the filming group with yes or no choices: people on camera, voiceover, AI voice, screen recordings, screenshots, existing footage, client clips, AI visuals, statics, filming time. Save `RUN/production.json`, then run `./wma production RUN/production.json` and tell them in two lines what it means for the ads (for example: "No one on camera, so we'll plan screen recordings, screenshots, and text-led video"). Follow these limits in every later stage.

### Phase 2. Research

- **`listening`** (layer one): follow `skills/social-listening`. Search Reddit and Google around the problem with no ICP filter, then show which groups of people show up, and flag the new ones.

- **`primary-research`**: follow `skills/customer-research`. Ask for six sales calls (two won, two lost, two that moved forward but didn't close) and any customer interviews. If they have none, don't stop the run: give them `templates/interview-guide.md` for later, and build the buying reasons, objections, and buyer words from their reviews, competitors' reviews, and Reddit instead. Write `research/primary-research.md` with a line at the top saying it comes from reviews and Reddit, not interviews. At the rank stage those count as `review_mentions`, at half the weight of an interview.
- **`ads-audit`**: follow `skills/own-ads-audit`. Ask how they'll share ad data, best option first. Run `./wma audit ...`, then show winners and losers in a small table. Skip with a note if they've never run ads.
- **`competitors`**: ask for three to five direct competitors with websites. Never guess.
- **`reviews`** and **`own-reviews`**: follow `skills/competitor-reviews`. Both run automatically. Show the top three themes from each: where they lose and where you win.
- **`building-blocks`**: run `skills/meta-ad-concepts` steps 1 and 2 on everything above, within the production limits. Include any new groups from listening as candidate avatars. Write `RUN/research/labels.json` from `templates/labels.json`: the six label sets (niche, audience, awareness, desire, format, hook) with a definition for each choice, plus up to six product probes. Every video review and every concept uses these labels.

### Phase 3. Strategy

- **`cp1`**: founder approves avatars (known and any new ones from listening), value scores, and the offer.
- **`plan`** and **`evidence`** (layer two: enrich known ICPs): follow `skills/opportunity-research`. Get budget approval first. Search volume through the ICP's own words; a broad competitor ad search sorted by Gemini for ICP fit (`./wma adfit`); video labels with a spot-check sample. Show what you found per source. Check `./wma seen RUN <link>` before any paid pull or review. Every video watched here gets a findings.json and the structured ten-question review in review.json (watch-video skill, `./wma videoreview RUN --prompt <id>`). Close `evidence` with `./wma findings RUN` and show `visuals/findings.html`: what worked in each video and the patterns across them. Say the top two or three patterns in the chat. `done evidence` also builds the research report (`visuals/report.html`): how many videos were reviewed, which are screened matches and why the rest aren't, and any duplicates caught. Link it.
- **`cp2`**: reviewer keeps references, spot-checks a random sample of labels (`./wma spotcheck`), and ranks complaints and wins.
- **`rank`**: build `RUN/research/angles.csv` (columns in `skills/opportunity-research`), including every new group from listening with zero buyer mentions. `./wma score RUN --explain` builds the opportunity matrix and opens `visuals/matrix.html` (buyer group x awareness, each cell's angles with score and evidence, untapped cells and gaps; then format x hook for the top three angles), with `visuals/scoring.html` behind every score. In the chat: link the matrix, name the strongest cell, the untapped ones, and the gaps, then the top three with one working line each (demand, opportunity, awareness, desire fit, boost, repeat), and name any untapped angles and why they ranked where they did. Say the weights are editorial and relative. Ask if any number looks wrong; comments on a row count.

### Phase 4. Concepts

- **`concepts`**: run `skills/meta-ad-concepts` steps 3 to 5. Then `./wma diversity RUN/concepts.json` and `./wma feasible RUN/concepts.json RUN/production.json`. Fix every gap, variation, or blocked concept before moving on. Then `./wma rules RUN`: every concept must pass the meta-ad-concepts rules (every matrix column including the research source, a top-10% awareness level, beliefs matched to the destination, a specific offer, two or three variations, the diversity test, and the batch spread). `done concepts` refuses until they pass. Show the user the pass/fail table.

### Phase 5. Choose what to test

Follow `skills/choose-test`. This phase narrows everything to one brief VideoClaw can act on.
- **`shortlist`**: first `./wma scorecard RUN`. Write Claude's two judged rows (proof, hook) to `RUN/scorecard.json` with a one-line reason each, then run it again. It opens `visuals/scorecard.html`: every concept scored on eight criteria, with a verdict (70 or more ready, 55 to 69 fix first, below 55 don't make it yet). Shortlist two or three from the top, with the references that fit and a draft hook. In the chat, a table: concept, total, verdict, weakest row. A rough first video can hide a good concept; the scorecard is how you tell.
- **`cp3`** (must have): reviewer and founder pick one concept. Each option on the decision page shows its scorecard total; put the total and weakest row in each option's `why`.
- **`references`**: the `reference-board` skill builds eight to 12 primary styles, **each one real video Claude has watched**, with its shots measured, plus videos strong on one element (hook, script, pacing, captions, messenger, proof, call to action, sound). Every candidate on the board has its findings, and the board's `why` for each video comes from them.
- **`cp3b`** (must have): pick the one video VideoClaw remakes shot for shot, then at most two element borrows. Writes `RUN/style.json`.
- **`brief`**: one concept, the primary style and element picks, the script wording, and which skill to apply. `./wma brief RUN RUN/brief.json` writes `RUN/videoclaw-brief.md`.

### Phase 6. Scripts

- **`assets`** (only if they film): for the picked concept, go through `templates/asset-checklist.md` with them: what exists, and what they'll record. Save `RUN/assets.md`.
- **`brand-assets`** (only if VideoClaw makes it): ask only for files that go into the video: logo, product images, packaging, screenshots, existing clips. Nothing to film or record. Tell them where to put the files with the full path of `RUN/assets/` (it exists from the start), or take them as chat uploads and copy them there yourself. List what arrived in `RUN/assets.md`.
- **`copy`**: follow `skills/meta-ad-copy` within the production limits. Then `./wma rules RUN` and fix every FAIL before anything else: at least five hooks that open a question in about two seconds with no intro, beats in the order of persuasion, proof, copyboarding, a reason to act now, buyer words used in the hooks or script, five primary texts, headlines, and descriptions, a real CTA button, the ad name, and who it's for and not for. `done copy` and the VideoClaw brief refuse a script that fails. Show the user the table. Write on-camera questions first. One file per concept at `RUN/scripts/<id>.md` using `templates/script.md`.
- **`lint`**: follow `skills/script-lint` (four Vale linters, up to three passes). Then bring the brief up to date with the final script: copy the hook, lines, and call to action into `brief.json` (`script`, and each remake row's `said`) word for word, and run `./wma brief RUN RUN/brief.json` again. The final review fails if any line in the brief isn't in the script.
- **`cp4`** (must have): script review before anything is made. Approving it builds `RUN/handoff.html`: three paths, make the video, tweak the script, or tweak the plan, plus an optional fourth, make it pop. Point them to it ("Time to make your WMA video") and ask which path, with clickable choices and "Make the video" first.
- **Make it pop (optional, after cp4 or after export).** Offer it once, never push it: "Want a short list of changes that would make the video land harder, with the evidence? Optional." If yes: read `research/findings.md`, the source video's findings, the brief, and the script. Write three to five recommendations of your own to `RUN/pop.json` as `{"recommendations": [{"area", "title", "why", "do"}]}`: things the numbers can't see (the first frame, what the proof shot needs to be checkable, a second-cut hook nobody in the niche uses, a line that reads as a claim). Each `why` names its evidence (a video, a time, a number, a buyer phrase). Before writing one, check it against `videoclaw-brief.md` and `style.json`: never recommend something the brief already does (caption position, which shot is longest, a borrowed element), and never change shot lengths, since the video copies the source shot for shot. Then `./wma pop RUN`: it adds the measured checks (hook length against the references, the beat they won on, the weak beat, unused buyer words, patterns the brief skips, pacing against the source, sound-off text, a hook variant) and builds `visuals/pop.html`. Show the page, say the top three in the chat, and ask which, if any, to take. Nothing is applied until they pick; a script change goes through "tweak the script", a plan change through its checkpoint. If they say no, move on and don't offer again.

### Phase 7. Video

- **`videoclaw`** (VideoClaw or both): this step is theirs. WMA has no connection to VideoClaw, so never say Claude handles it. Point them to the hand-off page's **Copy the brief** button: they paste `RUN/videoclaw-brief.md` into VideoClaw with the files in `RUN/assets/`. The remake map tells VideoClaw every shot. When the video comes back, they put it in `RUN/cuts/` (give the full path) or upload it in the chat and you copy it there. Then `./wma watch` it so checkpoint 5 can play it next to the source, and `done RUN videoclaw`. It won't close while `cuts/` has no video.
- **`record`** (only if they film): give them a shot list per approved script: the hooks to film, the questions to answer, and the screen recordings to capture. Ask them to put files in `RUN/footage/`. Pause until they confirm.
- **`edit`** (only if they film): follow `skills/video-edit`. Build a cut list per script and run `./wma edit RUN RUN/cuts/<id>.json`. Point them to the 9:16 and 4:5 files.
- **`cp5`** (must have): play each video next to the source video, sound off and on. Anything that drifts from the source's shots is a fix. In `proposals/cp5.json`, each option's `sources` lists our cut's path inside the run (`cuts/C1.mp4`) and the source video's URL, so the decision page plays both side by side.

### Phase 8. Launch

- **`launch`**: give them, per concept, the campaign name, ad names, primary text, headlines, descriptions, and CTA, ready to paste. One campaign per concept.

- **`cp6`**: weekly. Ask for results, compare with the audit baseline, and recommend scale, fix, or stop per concept.

### Finish

**Export the plan right after checkpoint 4.** `./wma export RUN` runs the final review first: the plan stages done and checkpoints 1 to 4 approved; the brief for the concept picked at checkpoint 3 and the video picked at 3b; the script and brief unchanged since checkpoint 4 (approve it again if they changed); concepts against the meta-ad-concepts rules and the diversity test; every script against the meta-ad-copy rules and the four Vale layers; every line in the brief placed in the approved script; no filming asks in VideoClaw mode; and production fit. It rebuilds `videoclaw-brief.md` from `brief.json` so VideoClaw always gets the current version. It refuses to write `plan.md` while anything fails. Show the table, fix every FAIL at its stage (`reopen` sends that stage and everything after it back), then export again.

Run `export` once more after launch: it then also checks the video is in `cuts/`. Tell them where the plan, scripts, cuts, and the map are.

**Changing an earlier decision.** Deciding a checkpoint again with different picks, or `reopen RUN STAGE`, sends every later stage back, because it was built on the old choice. Run `./wma reopen RUN STAGE --dry-run` first and tell them what will be redone before you do it. Sending a checkpoint back reopens the step it reviews (checkpoint 4 reopens the script).

## Organic content

Uses the same research. Follow `skills/organic-content` when they ask for it, and feed organic winners back into `assets`.

## Rules

- Never pass a checkpoint without a recorded decision.
- Never plan a shot, voice, or person the production profile doesn't allow.
- Never invent footage, people, voices, results, quotes, or reviews.
- Plain, punchy American English. Oxford commas. No em dashes.
- Keep runs in `runs/` (git ignores it). Never commit customer data.
