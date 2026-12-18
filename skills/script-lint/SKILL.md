---
name: script-lint
description: Use after meta-ad-copy writes a script, and on organic captions, to check the spoken and written lines with four Vale layers (ai-tells, Fiction, Voices with Human, AvoidAIWriting) and rewrite until clean.
---

# Script lint

`.vale.ini` runs these Vale packages together, in this order.

1. **ai-tells, the base layer.** Fingerprints of AI-written prose: dash habits, epigrams, abstract triads, clichés.
2. **Fiction, the storytelling layer.** Filter words and told emotions. Show the change instead of naming it.
3. **Voices with the Human voice, the spoken-feel layer.** Hedging, puffery, throat-clearing, weak verbs, recap endings, stock tics.
4. **AvoidAIWriting, the safety net.** Common AI patterns, with a measured false-positive rate.

## Setup (once)

Install Vale 3.24.0 or later from vale.sh, then run `vale sync` in the repo root.

## Loop

1. `python -m engine lint RUN/scripts/<id>.md`
   It checks only the Voiceover and On-screen text columns, plus lines under Hook, Primary text, Headline, and Description headings. Shot directions are skipped.
2. For each alert, rewrite the line. Keep the meaning, the proof, and the buyer's words.
3. Run it again. Stop after three passes.
4. List any alerts left, with a one-line reason to keep each, in the script's "Lint notes" section. The reviewer decides at checkpoint 4.

## Limits

- Vale checks words, not delivery. A clean script read by an AI voice still sounds AI.
- Story structure comes from meta-ad-copy's order of persuasion, not from the linter.
- If a Fiction rule doesn't fit ad scripts, such as dialogue punctuation, switch it off by name in `.vale.ini` instead of fighting it.
