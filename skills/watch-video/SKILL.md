---
name: watch-video
description: "Use whenever a stage needs to understand a video (the brand's own ads, competitor ads, outliers, references, organic posts): get the actual video and watch it frame by frame. Never ask the user to describe what happens in a video."
---

# Watch the video itself

**Rule: never ask the user to explain or describe what happens in a video.** A description loses the pacing, framing, captions, and delivery, which are the things we're trying to learn. Get the video and watch it.

## 1. Get the video (in this order)

1. **A connector.** Atria for the brand's own ad account (each ad's creative, plus its transcript) and for ad library ads. Treg for video files from social links and Gemini video review. Sandcastles for organic outliers.
2. **Claude in Chrome** (or the built-in browser) when no connector reaches it. Open the ad in Ads Manager (Ad preview, then the video), the Meta Ad Library page, or the post link. Use the user's own sign-in, which the browser already has. Play it and take screenshots across the whole video, at least one per second for the first three seconds and one every two seconds after. Read any on-page transcript or captions. If the page lets you download the video, ask before downloading, then use step 3's tool on the file.
3. **Ask for the file.** If neither works, ask the user to **upload the video file** (or share a folder of them, named like the ad names). Say exactly which ads you need, by name. Ask for the file, never for a description.

If a video can't be reached any of these ways, mark it **unwatched** and leave it out of every judgment. Don't guess from the ad name, the thumbnail, or the copy.

## 2. Watch it

With a file:

`./wma watch VIDEO --out RUN/research/watch/<ad-name>`

This writes contact sheets (`sheet.jpg`, then `sheet_2.jpg` and on for long videos, one frame per second; frame k is at k - 1 seconds), one frame from the middle of every detected shot (`shots/`), the cut timings (`cuts.json`), the shot list to fill (`shots.json`), and the audio (`audio.wav`). `watch.md` only lists what was measured.

- Read the sheets. Open `shots/` too: a shot shorter than a second can fall between the sheet's frames, and each one has its own frame there. Open single frames from `frames/` where you need detail, especially the first three seconds.
- Transcribe `audio.wav`, in this order: Atria's transcript if the ad came from there; a local transcriber if `./wma doctor` finds one (`whisper audio.wav --model base --output_format srt`); Gemini through Treg (one logged call). If none is available, say so and transcribe from the captions on screen, marked as captions.
- Fill `shots.json`, one row per shot: framing, what's on screen, on-screen text, and what's said with its time.
- The video file is copied next to its frames as `video.mp4`, so every page in the dashboard can play it (the findings page, the video gallery, the reference board, checkpoint 5). Don't delete it.
- **Watch with its source.** `./wma watch FILE --out RUN/research/watch/<id> --source <Ad Library link or post link>`. It refuses a file already in the run (same hash) and names the earlier one. Check a link before paying for it: `./wma seen RUN <link>`.
- **Write the findings.** Fill `findings.json` next to the shots, every field, starting with `kind` (own ad, competitor ad, outlier, reference, organic), so the gallery groups it: why it was picked (the evidence), the hook type from the fixed list (question, callout, number, mistake, object to lens, price shock, demo, before-after, story, statement) and *why it works* (the mechanism, not adjectives), the beats with start times (named from: hook, problem, agitate, proof, demo, story, objection, offer, cta; anything else goes in the beat's note), the strongest and weakest beat and why, what to copy (structure, shot, device; never words), what not to copy, and the buyer words heard. The `evidence` and `references` stages won't close while a watched video has no findings.
- **Run the structured review.** `./wma videoreview RUN --prompt <id>` prints the ten questions (six labels from labels.json with confidence, four scores) plus the product probes. Send it with the video to Gemini through Treg (one logged call), or answer it yourself from the frames, and save `review.json` next to the findings. `./wma videoreview RUN` checks them all. The findings say what worked; the review makes videos comparable and decides screened matches.
- Then `./wma findings RUN`. It gathers every video into `research/findings.md` and `visuals/findings.html`: hook types that keep showing up, the common beat order, pacing, what to copy. **Show the person this page** when the evidence stage closes, and say the two or three patterns in the chat: "Three of four winners open on an object, not a face. Proof is the strongest beat every time. Nobody is using a price hook yet."

Through the browser, fill the same `shots.json` and `findings.json` from your screenshots.

## 3. Check with the user, don't ask them to do it

Show the user a short summary of what you saw, with the contact sheet, and ask whether anything is off ("Is that the founder or an actor?"). They correct the read. They never write it.
