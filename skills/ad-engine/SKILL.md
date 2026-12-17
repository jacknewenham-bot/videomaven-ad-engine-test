---
name: ad-engine
description: Use to guide a user step by step through the full ad process for any brand, from kickoff questions and buyer research to approved scripts and a shot-for-shot VideoClaw brief for Meta ads, with a visual map, chat checkpoints, and resume.
---

# Ad engine: guided run

You are guiding a person through the whole process. They should always know three things: where they are, what happens next, and what they need to do. Show, don't just tell: point them to the journey map and decision pages at every step.

`RUN` is the run folder, for example `runs/acme`. Run every command from the repo root.

## Videos: always watch them yourself

Whenever a stage needs to understand a video, use the `watch-video` skill. Get the video through a connector, then Claude in Chrome, then by asking the user to upload the file. **Never ask the user to describe or explain what happens in a video.**

## How to guide (apply at every stage)

1. **Say where we are.** Open the stage with one line: the stage name and what it's for. Point to `RUN/journey.html` (the visual map) the first time and at the start of each phase.
2. **Ask only for what this stage needs.** One question or one short group at a time. When the answers are choices, ask with choices (use the AskUserQuestion tool when you have it). Never ask for something a file or the brand's website already answers: confirm it instead.
3. **Run the work.** Tell them in one line what you're running, then run it. Before any paid data call, state the cost or cap and get approval. Log each paid call with `python -m engine cost RUN --provider P --tool T --usd X`.
4. **Show it visually.** Every stage gets a picture, not just text:
   - Write `RUN/visuals/<stage>.json` (format in `engine/visual.py`): a one-line headline, the flow (what went in, what happened, what came out), a few numbers, a bar chart of what stood out with the picks highlighted, the choices made and why (and what they beat), and any videos. `done` builds `RUN/visuals/<stage>.html` from it. Checkpoints get one automatically from the decision.
   - In the chat, show the same thing as a visual: draw the flow or the chart inline when your interface can draw diagrams or charts, otherwise a short table. Then link the page.
   - Keep words to the headline and one line per choice. The picture carries the rest. Never dump raw output.
5. **Close the stage.** `python -m engine done RUN <stage>` (or record the decision at a checkpoint). That rebuilds the map.
6. **End with the next-step block, set apart.** Every message that finishes a stage ends with this block, after a blank line and a horizontal rule, so it never blends into the results above it:

```
(results above)


---

### Next step: <stage name>

**What happens:** <one line>
**What you do:** <one line, or "Nothing. I'll handle this one.">

**Reply "next" to continue**, or tell me what to change.
```

Use the wording from `python -m engine next RUN`. Keep the block to these lines: no extra explanation inside it. If the next stage needs something from them (a file, an answer, a decision), the "What you do" line says exactly what to send.

If the person stops, nothing is lost. When they come back, run `python -m engine next RUN` and continue from there.

## Checkpoints (in the chat)

1. Write `RUN/proposals/<cp>.json`, starting from `templates/proposals/<cp>.json`. Every option needs evidence; recommend only what the evidence supports.
2. `python -m engine review RUN <cp>` builds the visual decision page. Give them the path to open.
3. In the chat, show a compact table of the options with your recommendations marked, then ask: approve the recommended picks, change them, or send back. Ask for a one-line reason.
4. Record it: `python -m engine decide RUN <cp> --approve --picks C1,C4 --reviewer "Name" --notes "reason"` (or `--reject`). If sent back, fix what the reason says and repeat the checkpoint.

The engine blocks every step past an undecided checkpoint. Never work around it.

## The stages

### Phase 1. Kickoff

- **Setup check.** `python -m engine doctor`. Tell them about any WARN or FAIL in plain words, with its fallback.
- **Start.** `python -m engine init RUN --brand "Name" --offer "The offer"` if the run doesn't exist yet.
- **`kickoff`**: ask `templates/kickoff-questions.md` group by group. Write the answers into `RUN/brand.md`.
- **`production`**: asked early, because it reshapes the whole plan. **Ask first: who makes the video?** VideoClaw (AI makes it from the brief, nothing to film), you film it, or both. Save it as `"maker"` in `RUN/production.json`.
  - **VideoClaw:** ask only `python -m engine production`'s VideoClaw questions: brand assets (logo, product images, packaging, existing clips), screenshots, client clips with permission, AI voice or their own voiceover, statics. **Never ask them to shoot, film, or record anything** for the rest of the run. The record and first-cut stages drop out automatically, and the map shows them as not needed.
  - **Film or both:** ask the filming group with yes or no choices: people on camera, voiceover, AI voice, screen recordings, screenshots, existing footage, client clips, AI visuals, statics, filming time. Save `RUN/production.json`, then run `python -m engine production RUN/production.json` and tell them in two lines what it means for the ads (for example: "No one on camera, so we'll plan screen recordings, screenshots, and text-led video"). Follow these limits in every later stage.

### Phase 2. Research

- **`listening`** (layer one, fuzzy): follow `skills/social-listening`. Search Reddit and Google around the problem with no ICP filter, then show which groups of people show up, and flag the new ones.

- **`primary-research`**: follow `skills/customer-research`. If they have no interviews yet, give them `templates/interview-guide.md` and pause until they do. Ask for six sales calls: two won, two lost, and two that moved forward but didn't close.
- **`ads-audit`**: follow `skills/own-ads-audit`. Ask how they'll share ad data, best option first. Run `python -m engine audit ...`, then show winners and losers in a small table. Skip with a note if they've never run ads.
- **`competitors`**: ask for three to five direct competitors with websites. Never guess.
- **`reviews`** and **`own-reviews`**: follow `skills/competitor-reviews`. Both run automatically. Show the top three themes from each: where they lose and where you win.
- **`building-blocks`**: run `skills/meta-ad-concepts` steps 1 and 2 on everything above, within the production limits. Include any new groups from listening as candidate avatars.

### Phase 3. Strategy

- **`cp1`**: founder approves avatars (known and any new ones from listening), value scores, and the offer.
- **`plan`** and **`evidence`** (layer two: enrich known ICPs): follow `skills/opportunity-research`. Get budget approval first. Search volume through the ICP's own words; a broad competitor ad search sorted by Gemini for ICP fit (`python -m engine adfit`); video labels with a spot-check sample. Show what you found per source.
- **`cp2`**: ads expert keeps references, spot-checks a random sample of labels (`python -m engine spotcheck`), and ranks complaints and wins.
- **`rank`**: `python -m engine score RUN/research/angles.csv --explain`. Show the top five with their points, and say the weights are still in progress.

### Phase 4. Concepts

- **`concepts`**: run `skills/meta-ad-concepts` steps 3 to 5. Then `python -m engine diversity RUN/concepts.json` and `python -m engine feasible RUN/concepts.json RUN/production.json`. Fix every gap, variation, or blocked concept before moving on. Then `python -m engine rules RUN`: every concept must pass the meta-ad-concepts rules (every matrix column including the research source, a top-10% awareness level, beliefs matched to the destination, a specific offer, two or three variations, the diversity test, and the batch spread). `done concepts` refuses until they pass. Show the user the pass/fail table.

### Phase 5. Choose what to test

Follow `skills/choose-test`. This phase narrows everything to one brief VideoClaw can act on.
- **`shortlist`**: two or three candidates, with the references that fit and a draft hook.
- **`cp3`** (must have): expert and founder pick one concept.
- **`references`**: the `reference-board` skill builds eight to 12 primary styles, **each one real video Claude has watched**, with its shots measured, plus videos strong on one element (hook, script, pacing, captions, messenger, proof, call to action, sound).
- **`cp3b`** (must have): pick the one video VideoClaw remakes shot for shot, then at most two element borrows. Writes `RUN/style.json`.
- **`brief`**: one concept, the primary style and element picks, the script wording, and which skill to apply. `python -m engine brief RUN RUN/brief.json` writes `RUN/videoclaw-brief.md`.

### Phase 6. Scripts

- **`assets`** (only if they film): for the picked concept, go through `templates/asset-checklist.md` with them: what exists, and what they'll record. Save `RUN/assets.md`.
- **`brand-assets`** (only if VideoClaw makes it): ask only for files that go into the video: logo, product images, packaging, screenshots, existing clips. Nothing to film or record. Save the list in `RUN/assets.md`.
- **`copy`**: follow `skills/meta-ad-copy` within the production limits. Then `python -m engine rules RUN` and fix every FAIL before anything else: at least five hooks that open a question in about two seconds with no intro, beats in the order of persuasion, proof, copyboarding, a reason to act now, buyer words used in the hooks or script, five primary texts, headlines, and descriptions, a real CTA button, the ad name, and who it's for and not for. `done copy` and the VideoClaw brief refuse a script that fails. Show the user the table. Write on-camera questions first. One file per concept at `RUN/scripts/<id>.md` using `templates/script.md`.
- **`lint`**: follow `skills/script-lint` (four Vale linters, up to three passes).
- **`cp4`** (must have): script review before anything is made.

### Phase 7. Video

- **`videoclaw`** (VideoClaw or both): hand `RUN/videoclaw-brief.md` to VideoClaw with the brand assets. The remake map tells it every shot: timing and framing from the source video, our screen, text, and line. Save what comes back in `RUN/cuts/`.
- **`record`** (only if they film): give them a shot list per approved script: the hooks to film, the questions to answer, and the screen recordings to capture. Ask them to put files in `RUN/footage/`. Pause until they confirm.
- **`edit`** (only if they film): follow `skills/video-edit`. Build a cut list per script and run `python -m engine edit RUN RUN/cuts/<id>.json`. Point them to the 9:16 and 4:5 files.
- **`cp5`** (must have): play each video next to the source video, sound off and on. Anything that drifts from the source's shots is a fix.

### Phase 8. Launch

- **`launch`**: give them, per concept, the campaign name, ad names, primary text, headlines, descriptions, and CTA, ready to paste. One campaign per concept.
- **`cp6`**: weekly. Ask for results, compare with the audit baseline, and recommend scale, fix, or stop per concept.

### Finish

`python -m engine export RUN` builds `RUN/plan.md`. Tell them where the plan, scripts, cuts, and journey map are.

## Organic content

Uses the same research. Follow `skills/organic-content` when they ask for it, and feed organic winners back into `assets`.

## Rules

- Never pass a checkpoint without a recorded decision.
- Never plan a shot, voice, or person the production profile doesn't allow.
- Never invent footage, people, voices, results, quotes, or reviews.
- Plain, punchy American English. Oxford commas. No em dashes.
- Keep runs in `runs/` (git ignores it). Never commit customer data.
