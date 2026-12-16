---
name: watch-video
description: Use whenever a stage needs to understand a video (the brand's own ads, competitor ads, outliers, references, organic posts): get the actual video and watch it frame by frame. Never ask the user to describe what happens in a video.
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

`python -m engine watch VIDEO --out RUN/research/watch/<ad-name>`

This writes a contact sheet (`sheet.jpg`, one frame per second), the cut timings (`cuts.json`), the audio (`audio.wav`), and a shot log to fill (`watch.md`).

- Read `sheet.jpg`. Open single frames from `frames/` where you need detail, especially the first three seconds.
- Transcribe `audio.wav`: Atria's transcript if the ad came from there, Gemini through Treg, or a local transcriber if installed. Paste it into `watch.md` with timestamps.
- Fill the shot log second by second: what's on screen, on-screen text, and what's said.
- Fill the labels: hook, format, messenger, awareness, desire, pacing (cuts per 10 seconds is already measured), captions, proof, call to action, and sound.

Through the browser, fill the same `watch.md` from your screenshots.

## 3. Check with the user, don't ask them to do it

Show the user a short summary of what you saw, with the contact sheet, and ask whether anything is off ("Is that the founder or an actor?"). They correct the read. They never write it.
