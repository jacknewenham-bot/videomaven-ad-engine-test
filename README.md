# Ad engine (test)

Buyer research in, approved scripts and a shot-for-shot VideoClaw brief out. Works for any brand. Claude guides you step by step, asks only what it needs, shows you a visual map of where you are and a visual summary of every stage, and stops for a person to decide at every key point.

See the process, original vs proposed: open `docs/process.html` in a browser.

## How a run feels

1. You say: "Run the ad-engine skill for runs/my-brand."
2. Claude asks the kickoff questions, a few at a time: the business, **the offer these ads promote**, **who makes the video (VideoClaw, or you film it)**, customers, proof, ad data, competitors.
3. Claude opens your run as a local web page (`python -m engine serve runs/my-brand`, at http://127.0.0.1:8765). It updates itself as each stage finishes.
4. At every checkpoint the page shows what to weigh, what Claude recommends, and the options as clickable cards with the evidence one click away. Click your picks, give a one-line reason, press Approve. It's recorded. Or answer in the chat; both work.
5. `runs/my-brand/journey.html` updates after every step: a map of all eight phases, what's done, what's next, and every place you come in.
6. Every stage gets its own page in `runs/my-brand/visuals/`: what went in, what happened, what came out, a chart of what stood out, and the choices made and why. The map links to each one.
7. Once the script is approved, a hand-off page gives you three paths: make the video (copy the brief into VideoClaw), tweak the script, or tweak the plan.
8. You end with a plan, approved scripts, and a VideoClaw brief that remakes one proven video shot for shot (or captioned first cuts, if you film your own).

Stop any time. Next session, Claude picks up where you left off.

## The flow

```mermaid
flowchart TD
  subgraph P1[1. Kickoff]
    K{{Kickoff interview}} --> PR{{Production check: VideoClaw makes it, or you film?}}
  end
  subgraph P2[2. Research]
    OL[Layer 1: open social listening, no ICP filter] --> A[Primary research: customer interviews + sales calls]
    A --> AA[Own ads audit]
    AA --> C{{You enter your direct competitors}}
    C --> D[Competitors' negative reviews: where they lose]
    D --> D2[Your own reviews: where you win]
    D2 --> E[meta-ad-concepts: building blocks]
  end
  subgraph P3[3. Strategy]
    CP1{{Checkpoint 1: founder}} --> F[Plan layer 2]
    F --> G[Layer 2, enrich known ICPs: keywords in ICP words, Reddit, broad competitor ads sorted for ICP fit, outlier videos, video review]
    G --> CP2{{Checkpoint 2: ads expert, spot-check labels}}
    CP2 --> H[Rank angles]
  end
  subgraph P4[4. Concepts]
    I[meta-ad-concepts: concept matrix + diversity + feasibility]
  end
  subgraph P5[5. Choose what to test]
    SL[Shortlist 2 or 3 concepts] --> CP3{{Checkpoint 3: pick one}}
    CP3 --> RB[Reference board: 8 to 12 watched videos plus element picks] --> CP3B{{Checkpoint 3b: the one video to copy}}
    CP3B --> VB[VideoClaw brief: remake map, shot for shot]
  end
  subgraph P6[6. Scripts]
    J[Brand assets: logo, product, screenshots] --> L[meta-ad-copy: hooks, scripts, ad copy]
    L --> V[Vale linters: ai-tells, Fiction, Voices, AvoidAIWriting]
    V --> CP4{{Checkpoint 4: script review}}
  end
  subgraph P7[7. Video]
    VC[VideoClaw remakes the source video] --> CP5{{Checkpoint 5: side by side with the source}}
    R{{Only if you film: record}} -.-> X[First cut: 9:16 and 4:5] -.-> CP5
  end
  subgraph P8[8. Launch]
    N{{Launch: one campaign per concept}} --> CP6{{Checkpoint 6: weekly results}}
  end
  PR --> OL
  E --> CP1
  H --> I
  I --> SL
  VB --> J
  CP4 --> VC
  CP4 -.-> R
  CP5 --> N
  CP6 -.-> A
```

Hexagons are where you come in. Dotted steps run only if you film your own video. If VideoClaw makes it, nothing asks you to shoot or record.

## Quick start

Needs Python 3.10 or later and nothing else to plan. ffmpeg is needed to watch videos and make first cuts, Vale for the writing check; `setup.sh` installs both where it can. macOS, Linux, and Windows (run the shell scripts from Git Bash). If `python` isn't found on your machine, use `python3`.

```bash
git clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test
cd videomaven-ad-engine-test
./setup.sh                 # installs ffmpeg and Vale if it can, links the skills, checks your setup
./examples/demo.sh         # walks every stage with a fictional brand (MAKER=film for the filming path)
python -m engine serve runs/demo    # opens the demo run as a web page
python -m engine init runs/my-brand --brand "My Brand" --offer "What we sell"
```

Then open the folder in Claude Code and say: "Run the ad-engine skill for runs/my-brand." Claude starts the dashboard and gives you the link.

If Claude Code doesn't see the skills (it happens when a clone drops symlinks, mostly on Windows), run `python -m engine doctor --fix`. `init` does this on its own too.

Full setup, which tools to connect, and what to do without them: [docs/setup.md](docs/setup.md). Check your setup any time with `python -m engine doctor`.

The run's pages follow videomaven.com's branding (paper, ink, mint, Figtree, a squared all-caps display face) in one system dealt with the `design-taste-frontend` skill (tasteskill). It's baked into `engine/theme.py`; install the skill itself only if you want to restyle: `./setup.sh --design`. Figtree ships in the repo under its OFL license; the site's licensed display face is replaced by Bruno Ace from Google Fonts, with a system fallback offline.

## What you get

- `journey.html`: the visual map of the run, rebuilt after every step (the dashboard's home page)
- `handoff.html`: what to do next once the script is approved
- `visuals/<stage>.html`: a visual summary of each stage and the choices made
- `style.json`: the one video to copy, its measured shots, and any borrowed elements, from checkpoint 3b
- `research/watch/<video>/`: what Claude saw in each video: frames, a contact sheet, cut timings, the shot list, and the transcript
- `research/skill-rules.md`: the pass/fail table for the meta-ad-concepts and meta-ad-copy rules
- `reviews/<checkpoint>.html`: a decision page per checkpoint
- `research/`: primary research, the ads audit, where competitors lose, where you win, evidence, and ranked angles
- `research/listening.md`: which groups of people talk about the problem, including new ones
- `concepts.json`: five to 10 distinct, producible concepts
- `videoclaw-brief.md`: the single brief VideoClaw acts on: one concept, the one video to copy with a shot-by-shot remake map, the script wording, and which skill to apply
- `scripts/<concept>.md`: buyer words, five hooks, a script in the order of persuasion, proof, objections answered, and five versions each of primary text, headline, and description
- `cuts/`: the video VideoClaw returns, or, if you film, captioned first cuts in 9:16 and 4:5 from your footage
- `plan.md`: everything above in one document

## Commands

| Command | What it does |
| --- | --- |
| `doctor` | Check your setup and say what's missing |
| `init RUN --brand --offer` | Start a run, with starter files and the journey map |
| `serve RUN` | Open the run as a live local web page: the map, every stage, and clickable checkpoints that record your decision |
| `handoff RUN` | Build the what-to-do-next page: make the video, tweak the script, or tweak the plan |
| `next RUN` | Where you are, what happens next, what you need to do |
| `status RUN` | Every stage by phase, with where you come in |
| `journey RUN` | Rebuild the visual map |
| `rules RUN` | Check concepts and scripts against the meta-ad-concepts and meta-ad-copy rules. `done` won't close those stages until they pass |
| `watch VIDEO --out DIR` | Frames, a contact sheet, cut timings, and audio, so Claude watches the video itself |
| `visual RUN STAGE` | Build a stage's visual summary from `visuals/STAGE.json` |
| `style RUN [--check]` | Check the reference board, or write `style.json` from the checkpoint 3b picks |
| `done RUN STAGE` | Mark a step done (blocked past undecided checkpoints) |
| `review RUN cpN` | Build the decision page from `RUN/proposals/cpN.json` |
| `decide RUN cpN --approve --picks C1,C4 --notes "why"` | Record a decision (or `--reject`, or a decision file) |
| `reopen RUN STAGE` | Send a stage back |
| `cost RUN --provider --tool --usd` | Log a paid data call |
| `adfit competitor-ads.csv --named competitors.md` | Keep only competitor ads that fit the ICP and niche |
| `audit ads-export.csv` | Score your own ads: winners, losers, baseline |
| `themes reviews.csv` | Competitors' negative reviews: where they lose |
| `themes own-reviews.csv --positive` | Your positive reviews: where you win |
| `listen listening.csv --known ...` | Open social listening: which groups show up, which are new |
| `spotcheck video-labels.csv` | Random sample of AI labels for the expert; `--score` reports accuracy |
| `score angles.csv --explain` | Rank angles, showing the points (weights in progress) |
| `brief RUN brief.json` | Write the single VideoClaw brief |
| `production [profile.json]` | The production questions, or the limits to give the AI |
| `feasible concepts.json profile.json` | Flag concepts you can't produce |
| `diversity concepts.json` | Run the concept diversity test |
| `lint script.md` | Run the four Vale linters on a script |
| `edit RUN cutlist.json` | Cut real footage into captioned 9:16 and 4:5 videos |
| `export RUN` | Build `plan.md` |

## Skills

| Skill | Use |
| --- | --- |
| `ad-engine` | Guides the whole run, step by step |
| `social-listening` | Layer one: open listening on Reddit and Google, no ICP filter |
| `customer-research` | Primary research: customer interviews and sales calls (won, lost, and stalled) |
| `own-ads-audit` | Your own campaigns, videos, and performance |
| `competitor-reviews` | Review audit: where competitors lose, where you win |
| `opportunity-research` | Layer two, enrich known ICPs: keywords in the ICP's words (DataForSEO), Reddit, broad competitor ads sorted for ICP fit (Meta Ad Library, Atria, Gemini), outlier videos (Sandcastles), video review with spot checks, ranking |
| `choose-test` | Shortlist, pick one, and write the VideoClaw brief |
| `watch-video` | Gets the actual video (connector, Claude in Chrome, or your upload) and watches it frame by frame. Never asks you to describe one |
| `reference-board` | Eight to 12 styles to copy, plus videos strong on one element; pick one style at checkpoint 3b |
| `meta-ad-concepts` | Building blocks and the concept matrix |
| `meta-ad-copy` | Hooks, scripts, and ad copy |
| `script-lint` | The four Vale linters |
| `video-edit` | First cuts from real footage |
| `organic-content` | Organic content from the same research |

## Writing check (Vale)

Four [Vale](https://vale.sh) linters check every line people hear or read:

1. **ai-tells**, the base layer: fingerprints of AI writing
2. **Fiction**, the storytelling layer: show it, don't tell it
3. **Voices** with the **Human** voice, the spoken-feel layer: no hedging, puffery, or stock tics
4. **AvoidAIWriting**, the safety net: common AI patterns, low false positives

## Sources for the Meta skills

meta-ad-concepts and meta-ad-copy are built from six videos:

1. Sam Piliero, Alex Hormozi's Facebook Ads Strategy for 2026
2. Mark Builds Brands, The entire Meta ads algorithm explained in 21 mins
3. Ben Heath, The BEST Facebook Ads Tutorial For Beginners in 2027
4. Sean Ferres, How To Write Meta Ads That Print In 2026
5. Dara Denney, The 5 Levels of Creative Diversity
6. Fraser Cottrell, Copy This Meta Ads Strategy: Creative Diversity Post Andromeda

Numbers in the skills come from auto-captions and creators' own claims, so check them before quoting.

## Privacy

Runs hold customer interviews and call recordings. Keep them in `runs/`, which git ignores. Never commit them to a public repo.

## Tests

```bash
python -m pytest -q
```
