# Setup

## 1. The repo (2 minutes)

```bash
git clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test
cd videomaven-ad-engine-test
./setup.sh
```

`setup.sh` checks for Python 3.10+ and installs Vale and ffmpeg with Homebrew if it can. It then syncs the Vale styles and installs pytest. Last, it runs `./wma doctor` (add `--fix` to repair the skill links if Claude Code can't see the skills).

On Windows, use WSL, or install Python and Vale by hand and run `vale sync` and `./wma doctor`.

Keep the folder's path free of square brackets (a folder like `[Final] Projects`). The test runner, pytest, refuses to run inside one, so `python3 -m pytest` fails there. WMA itself still works.

Run every command as `./wma ...` from the `videomaven-ad-engine-test` folder. It finds a Python that works on your machine, so it works on a Mac that has only `python3`.

## 2. Check everything

```bash
./wma doctor
```

It reports OK, WARN, or FAIL for each item, with what to do. WARN items have fallbacks. Only FAIL items stop a run.

## 3. Tools for the research steps

Connect what you have. Each skill says what to do when a tool is missing.

| Tool | Used for | How to connect | Without it |
| --- | --- | --- | --- |
| Claude Code | Running the skills | Open this folder in Claude Code | Any agent that reads SKILL.md files |
| Treg | Keyword volume (DataForSEO), Reddit, review scraping, video files, Gemini video review | Connect the Treg connector in Claude, or install the CLI from treg.to and run `treg login` | Paste keyword exports, review exports, and links by hand |
| Atria | Your ad account (own ads audit), competitor ad library | Connect the Atria connector in Claude, then connect the Meta ad account inside Atria | Ads Manager export plus video files (`templates/ads-export-checklist.md`) |
| Sandcastles | Organic outlier videos | Connect the Sandcastles connector in Claude | Pick outlier videos by hand and paste links |
| Vale | The four-layer writing check | `brew install vale`, then `vale sync` | Skip lint; the reviewer reads aloud at checkpoint 4 |
| ffmpeg | Watching videos (frames, cuts, audio) and first cuts if you film | `brew install ffmpeg` | An editor cuts from the cut list |

## 4. Try the demo

```bash
./examples/demo.sh
```

It runs a fictional coffee brand through all 28 stages and writes `runs/demo/plan.md` and a checkpoint page at `runs/demo/reviews/cp3.html`.

## 5. Start a real brand

```bash
./wma init runs/my-brand --brand "My Brand" --offer "What we sell"
```

This creates `runs/my-brand/` with starter files, folders, and `journey.html`, the visual map. Then, in Claude Code: "Run the ad-engine skill for runs/my-brand." Claude asks the kickoff questions, then guides you through every stage.

## What you'll need from the brand

- Five to eight customer interviews, or time to run them
- Sales call recordings, ideally two won, two lost, and two that progressed but didn't close
- Ad data from a connected account, or an Ads Manager export plus video files
- Three to five direct competitors
- Production answers, asked at kickoff. First, which tool builds the video (VideoClaw, VideoMaven, or another), or whether you film it. If a tool builds it, which brand assets you can share. If you film, who's on camera and who records the voice
- Someone to make each checkpoint decision (founder and a reviewer)
- People to film the approved scripts, only if you film your own video
