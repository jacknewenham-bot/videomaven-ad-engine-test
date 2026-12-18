# WMA

WMA turns buyer research into one approved ad plan and a shot-for-shot VideoClaw brief, with you deciding at seven checkpoints.

Buyer research in, approved scripts and a shot-for-shot VideoClaw brief out. Works for any brand. Claude asks the questions, does the research, and stops for you to decide at every checkpoint. You see the whole run as a web page.

## Start here (one paste)

**You need:** [Claude Code](https://claude.com/claude-code), Python 3.10 or later, and git. macOS, Linux, or Windows (Git Bash).

Paste this in Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash
```

It downloads the repo to `~/videomaven-ad-engine-test`, installs ffmpeg and Vale where it can, links the skills, and opens Claude Code in the folder. Claude offers you a two-minute look at a finished example or, the recommended choice, to start your run. It then asks for your brand and the offer, opens your run as a web page (http://127.0.0.1:8765), asks one thing at a time, does the research, and stops at seven checkpoints for you to decide, each on its own page you click through.

Already know the brand? Add it and skip that question:

```bash
curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash -s -- --brand "My Brand" --offer "What the ads promote"
```

**Using the Claude app instead of Terminal?** In the Code tab, open a folder and say "Clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test and set it up". When it finishes, open the new `videomaven-ad-engine-test` folder as your project and say **run this**.

**Coming back later:** open the folder in Claude Code and say **run this**. It picks up where you left off.

Prefer to do it by hand? `git clone`, `./setup.sh`, `python -m engine init runs/my-brand --brand "My Brand" --offer "What the ads promote"`, then in Claude Code: "Run the ad-engine skill for runs/my-brand." The install line with `--no-launch` does the first two steps without opening Claude Code.

## What happens in a run

1. **Kickoff.** The business, the offer these ads promote, and **who makes the video**: VideoClaw (nothing to film) or you. If VideoClaw, nobody ever asks you to shoot or record.
2. **Research.** Open social listening, your customer interviews and sales calls, your own ads watched one by one, competitors' negative reviews (where they lose), your own reviews (where you win).
3. **Strategy.** Checkpoint 1: you approve the buyers and the offer. Then layer two: search in the buyer's words, communities, competitor ads sorted for fit, outlier videos. Checkpoint 2: you spot-check the labels.
4. **Concepts.** A matrix of different ad concepts, checked against the meta-ad-concepts rules.
5. **Choose what to test.** Checkpoint 3: one concept. Then a board of 8 to 12 real videos, each watched with every shot measured. Checkpoint 3b: the one video VideoClaw copies shot for shot.
6. **Scripts.** Hooks, script, and ad copy, checked against the meta-ad-copy rules and four Vale writing layers. Checkpoint 4: you read it aloud and approve.
7. **Video.** The hand-off page: make the video (copy the brief into VideoClaw), tweak the script, or tweak the plan. Checkpoint 5: the result next to the source.
8. **Launch.** One campaign per concept. Checkpoint 6: weekly results against your baseline.

Before the plan is written, a final review runs every check once more over the whole thing: the skill rules, the four writing layers, the brief against the approved script, and production fit. Nothing ships while a check fails.

Every stage gets its own page: what went in, what happened, what came out, a chart, and the choices made and why.

See the process, original vs proposed: open `docs/process.html` in a browser.

## Setup details

ffmpeg is needed to watch videos and make first cuts, Vale (3.24 or later) for the writing check. `setup.sh` installs both where it can: Vale as a prebuilt binary into `~/.local/bin` on Linux and Intel Macs (Homebrew builds it from source there, which takes 20 minutes), through Homebrew on Apple Silicon. On Windows, install them from ffmpeg.org and vale.sh.

If Claude Code doesn't see the skills (it happens when a clone drops symlinks, mostly on Windows), run `python -m engine doctor --fix`. `init` does this on its own too.

Full setup, which tools to connect, and what to do without them: [docs/setup.md](docs/setup.md). Check your setup any time with `python -m engine doctor`.

The run's pages follow videomaven.com's branding (paper, ink, mint, Figtree, a squared all-caps display face) in one system dealt with the `design-taste-frontend` skill (tasteskill). It's baked into `engine/theme.py`; install the skill itself only if you want to restyle: `./setup.sh --design`. Figtree and Bruno Ace (standing in for the site's licensed display face) ship in the repo under their OFL licenses and are embedded in every page, so the pages look the same offline.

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
    G --> CP2{{Checkpoint 2: reviewer, spot-check labels}}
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

## What you get

- `journey.html`: the visual map of the run, rebuilt after every step (the dashboard's home page)
- `handoff.html`: what to do next once the script is approved
- `visuals/pop.html` (optional): how to make the video land harder, each change with its evidence
- `visuals/<stage>.html`: a visual summary of each stage and the choices made
- `style.json`: the one video to copy, its measured shots, and any borrowed elements, from checkpoint 3b
- `research/watch/<video>/`: what Claude saw in each video: frames, a contact sheet, cut timings, the shot list, the transcript, and `findings.json` (hook, beats, what worked)
- `visuals/videos.html`: every video the run found and watched, playable in the browser, plus the cuts that came back
- `visuals/research.html` and `research/activity.csv`: what Claude searched and scraped, source by source, with links
- `visuals/matrix.html`: the opportunity matrix, where every angle sits and what backs it
- `visuals/scoring.html`: how the angles were ranked, every factor for every angle
- `visuals/scorecard.html`: each concept scored on eight criteria, with a verdict, before any video
- `visuals/report.html` and `research/{ranking,video-reviews,cells,picks,sources}.csv`: every video's labels and why it did or didn't count, each concept's gaps, duplicates caught
- `comments.jsonl`: every comment left on the pages, with Claude's replies
- `research/findings.md` and `visuals/findings.html`: what the videos taught us, one video at a time and the patterns across them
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
| `final RUN` | Final review of the finished plan: every skill rule, the four Vale layers, the brief, production fit. `export` runs it and refuses while anything fails |
| `handoff RUN` | Build the what-to-do-next page: make the video, tweak the script, tweak the plan, or make it pop |
| `pop RUN` | Optional: recommendations to make the video land harder, measured against the references plus Claude's own from `pop.json` |
| `next RUN` | Where you are, what happens next, what you need to do |
| `status RUN` | Every stage by phase, with where you come in |
| `journey RUN` | Rebuild the visual map |
| `rules RUN` | Check concepts and scripts against the meta-ad-concepts and meta-ad-copy rules. `done` won't close those stages until they pass |
| `videos RUN` | The video gallery: every video found and watched, playable, grouped by where it came from, plus our cuts |
| `searched RUN --source S --what W --query Q --found N` | Log a search or scrape so it shows on the research page (`--usd` logs the cost too) |
| `research RUN` | The research activity page: every source, what it turned up, every search |
| `score RUN` | Rank angles, every factor shown: writes `ranking.csv` and the scoring page |
| `matrix RUN` | The opportunity matrix: buyer group x awareness with each cell's score and evidence, and format x hook for the top angles |
| `report RUN` | The research report: ranking, reviews, cells, picks, and sources CSVs, plus the report page |
| `scorecard RUN` | Score each concept on eight criteria before any video is made |
| `videoreview RUN [--prompt ID]` | The ten-question structured video review: print the request, or check every review |
| `seen RUN LINK` | Has this ad or post been watched already? Check before paying |
| `cache RUN KIND KEY [VALUE]` | Look up or save something already paid for, such as an Atria advertiser ID |
| `comments RUN` | Read the comments left on the pages; `--resolve ID --reply "..."` to answer |
| `open RUN [PAGE]` | Open the dashboard in the browser (starts it if needed) |
| `findings RUN` | What every watched video taught us: hook, beats, strongest beat, what to copy, and the patterns across them |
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
| `spotcheck video-labels.csv` | Random sample of AI labels for the reviewer; `--score` reports accuracy |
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
| `ad-engine` | Guides the whole WMA run, step by step |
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

## A finished example

`./examples/demo.sh && python -m engine serve runs/demo` walks a made-up coffee brand through all 28 stages with every answer pre-filled, so you can see what a finished run looks like. It's a tour, not a run: it asks nothing. To do it for real, open the folder in Claude Code and say "run this".

## Tests

```bash
python -m pytest -q
```
