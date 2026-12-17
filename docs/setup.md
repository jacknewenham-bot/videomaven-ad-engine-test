# Setup

## 1. The repo (2 minutes)

```bash
git clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test
cd videomaven-ad-engine-test
./setup.sh
```

`setup.sh` checks Python 3.10+, installs Vale and ffmpeg with Homebrew if it can, syncs the four Vale linter styles, installs pytest, and runs `python -m engine doctor` (add `--fix` to repair the skill links if Claude Code can't see the skills).

On Windows, use WSL, or install Python and Vale by hand and run `vale sync` and `python -m engine doctor`.

## 2. Check everything

```bash
python -m engine doctor
```

It reports OK, WARN, or FAIL for each item, with what to do. WARN items have fallbacks; only FAIL items stop a run.

## 3. Tools for the research steps

Connect what you have. Each skill says what to do when a tool is missing.

| Tool | Used for | How to connect | Without it |
| --- | --- | --- | --- |
| Claude Code | Running the skills | Open this folder in Claude Code | Any agent that reads SKILL.md files |
| Treg | Keyword volume (DataForSEO), Reddit, review scraping, video files, Gemini video review | Connect the Treg connector in Claude, or install the CLI from treg.to and run `treg login` | Paste keyword exports, review exports, and links by hand |
| Atria | Your ad account (own ads audit), competitor ad library | Connect the Atria connector in Claude, then connect the Meta ad account inside Atria | Ads Manager export plus video files (`templates/ads-export-checklist.md`) |
| Sandcastles | Organic outlier videos | Connect the Sandcastles connector in Claude | Pick outlier videos by hand and paste links |
| Vale | The four-layer writing check | `brew install vale`, then `vale sync` | Skip lint; the expert reads aloud at checkpoint 4 |
| ffmpeg | Watching videos (frames, cuts, audio) and first cuts if you film | `brew install ffmpeg` | An editor cuts from the cut list |

## 4. Try the demo

```bash
./examples/demo.sh
```

It walks every stage with a fictional coffee brand and writes `runs/demo/plan.md` and a checkpoint page at `runs/demo/reviews/cp3.html`.

## 5. Start a real brand

```bash
python -m engine init runs/my-brand --brand "My Brand" --offer "What we sell"
```

This creates `runs/my-brand/` with starter files, folders, and `journey.html`, the visual map. Then, in Claude Code: "Run the ad-engine skill for runs/my-brand." Claude asks the kickoff questions, then guides you through every stage.

## What you'll need from the brand

- Five to eight customer interviews, or time to run them
- Sales call recordings: two won, two lost, and two that progressed but didn't close
- Ad data: connected account, or an Ads Manager export plus video files
- Three to five direct competitors
- Production answers, asked at kickoff: who makes the video (VideoClaw or you), then brand assets, or who's on camera and who records voice if you film
- Someone to make each checkpoint decision (founder and an ads expert)
- People to film the approved scripts, only if you film your own video
