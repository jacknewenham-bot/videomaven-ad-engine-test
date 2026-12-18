---
name: own-ads-audit
description: Use to audit a brand's own Meta ads before planning new ones: pull every ad's video and performance, find winners and losers, and map gaps in creative diversity.
---

# Own ads audit

Learn from what the brand already ran before planning anything new. Skip this step only if they have never run ads (mark it done with "no ads").

## 1. Get the data (ask at kickoff, best option first)

1. **Connect the ad account (best).** Through Atria's ad-account connection, or by giving analyst access in Meta Business Manager. You get every ad, including paused ones, each with its video, metrics, and age, gender, and placement breakdowns. Atria can also tag and transcribe each creative. Check the credit balance first, resolve the ad account and advertiser IDs once (`python -m engine cache RUN atria-advertiser "<name>" <id>`), collapse variants of the same creative, and open the full detail only for the ads you'll watch.
2. **Export plus video files (good).** The video files are required, not optional: Claude watches each ad itself. Follow `templates/ads-export-checklist.md`: an ad-level Ads Manager export, a breakdown export, and the video files in a shared folder named exactly like the ad names.
3. **Ad Library link (weakest, extra only).** Outside the EU it mostly shows only active ads, has no performance numbers, and its IDs don't match Ads Manager. Use it to see live creative, never as the main source.

Record which option they used in `RUN/brand.md`.

## 2. Score every ad

`python -m engine audit RUN/research/ads-export.csv --out RUN/research/ads-audit.md`

This computes hook rate (3-second plays / impressions), hold rate (ThruPlays / 3-second plays), CTR, and cost per result, then marks winners and losers against the account's own medians. Ads under the spend floor (default $50) aren't judged.

## 3. Watch and tag

Watch every winner and loser **yourself**, using the `watch-video` skill: pull the video through the ad account connection, or open it in Ads Manager with Claude in Chrome, or ask the user to upload the file. Never ask the user to describe what happens in an ad. For each, record format, hook, messenger, awareness level, desire, length, and editing traits (pacing, captions, B-roll). Add these to `RUN/research/ads-audit.md`.

## 4. Conclude

- What the winners share. These traits get built into new scripts (meta-ad-copy asks for this).
- What the losers share. Don't repeat it.
- Which of the five creative diversity levels the account is missing: statics vs video, formats, awareness levels, desires, personas.
- Ads Meta likely treats as one ad (same script, new background or shirt).
- Who Meta is showing the ads to, from the demographic breakdown.
- A baseline (cost per result, hook rate, hold rate) for checkpoint 5 to beat.

These feed the building blocks, the production check (footage they already have), and checkpoint 1, where the founder confirms the read.
