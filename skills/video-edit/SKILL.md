---
name: video-edit
description: Use only when the brand films its own footage (production maker "film" or "both"), after scripts are approved and footage is in, to cut a captioned first draft of each ad in 9:16 and 4:5 from the script's timings.
---

# First cut

The cut uses only what people filmed. No AI voices, faces, or generated footage.

## 1. Check the footage

List `RUN/footage/`. For each approved script, match takes to the script's rows: hooks, answers, screen recordings, B-roll, and the call to action. If a planned shot is missing, tell the user which one and ask them to record it, or agree to drop that row.

## 2. Write the cut list

Start from `templates/cutlist.json` and save `RUN/cuts/<concept>.json`:
- One clip per script row, in order, with `in` and `out` seconds from the take.
- `caption`: the line people should read with the sound off. Short: two lines at most.
- `voiceover`: only if the script uses a separately recorded human voice track.
- `music`: optional, mixed quietly under the voice.

Aim for the length the reviewer approved (usually 15 to 25 seconds). The hook must land in the first three seconds.

## 3. Cut

`python -m engine edit RUN RUN/cuts/<concept>.json`

You get `RUN/cuts/<concept>-9x16.mp4` (Reels and Stories), `<concept>-4x5.mp4` (feeds), and `<concept>.srt`. Landscape or square shots sit over a blurred fill, so nothing important is cropped.

## 4. Check before the review

- Watch the first three seconds: does the hook land with the sound off?
- Read every caption against the approved script.
- Lint the captions: copy them into a temporary script file and run `python -m engine lint` on it.

Then write `RUN/proposals/cp5.json` and run checkpoint 5.

If ffmpeg isn't installed, say so, and hand the user the cut list so an editor can follow it.
