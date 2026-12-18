# WMA

WMA turns buyer research into one approved ad plan, a script, and a shot-for-shot brief for the tool that builds the video (VideoClaw, VideoMaven, or another). You make the call at seven checkpoints.

It works for any brand. Claude asks the questions and does the research. Then it stops at each checkpoint so you can decide, and you follow the whole run as a web page.

## Start here (one paste)

**You need** [Claude Code](https://claude.com/claude-code), Python 3.10 or later, and git, on macOS, Linux, or Windows (Git Bash).

Paste this in Terminal.

```bash
curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash
```

The script puts the repo in `~/videomaven-ad-engine-test` and installs ffmpeg and Vale where it can. It also links the skills and opens Claude Code in the folder.

Claude then offers two choices. Start your run (the recommended one), or take two minutes to look at a finished example first. For your run, Claude asks for your brand and the offer and opens your WMA page at http://127.0.0.1:8765. From there it asks one thing at a time and does the research. At each of the seven checkpoints you get a page to click through and decide on.

Already know the brand? Add it and skip that question.

```bash
curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash -s -- --brand "My Brand" --offer "What the ads promote"
```

**Using the Claude app instead of Terminal?** In the Code tab, open any folder on your computer and say "Clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test, set it up, and run this." Claude sets it up and starts your run in the same session. Next time, open the `videomaven-ad-engine-test` folder itself so the skills load from the start.

**Just testing?** Instead of **run this**, say **test WMA with dummy data**. Claude makes up the research and labels it as dummy data. It asks you only who decides the checkpoints, and pays for nothing.

**To come back later**, open the folder in Claude Code and say **run this**. Claude picks up where you left off and opens your page again.

**Your WMA page** opens in your browser by itself, and its link shows up in the chat after each step, so if the page ever fails to open you can click the link or ask Claude to open it again.

Prefer to do it by hand? Run `git clone` and `./setup.sh`, then `./wma init runs/my-brand --brand "My Brand" --offer "What the ads promote"`. In Claude Code, say "Run the ad-engine skill for runs/my-brand." The install line with `--no-launch` does the first two steps without opening Claude Code.

## What happens in a run

1. **Kickoff.** Claude asks about the business, the offer these ads promote, and **which tool builds the video**: VideoClaw, VideoMaven, another tool you name, or you film it. The output is the same either way, a script and a shot-for-shot plan. If a tool makes it, nobody ever asks you to shoot or record.
2. **Research.** Open social listening, your customer interviews and sales calls, and your own ads, one by one. Then competitors' negative reviews (where they lose) and your own reviews (where you win).
3. **Strategy.** At checkpoint 1 you approve the buyers and the offer. Layer two follows, with searches in the buyer's words, communities, competitor ads sorted for fit, and outlier videos. At checkpoint 2 you spot-check the labels.
4. **Concepts.** A matrix of different ad concepts, checked against the meta-ad-concepts rules.
5. **Choose what to test.** At checkpoint 3 you pick one concept. Claude builds a board of 8 to 12 real videos and measures every shot. At checkpoint 3b you pick the one video VideoClaw copies shot for shot.
6. **Scripts.** Hooks, the script, and ad copy, checked against the meta-ad-copy rules and four Vale writing layers. At checkpoint 4 you read it aloud and approve.
7. **Video.** The hand-off page gives you four paths. Make the video (copy the brief into VideoClaw), tweak the script, tweak the plan, or make it pop. At checkpoint 5 you see the result next to the source.
8. **Launch.** One campaign per concept. At checkpoint 6 you compare weekly results with your baseline.

Before Claude writes the plan, a final review runs the skill rules, the four writing layers, and the brief check once more over the whole thing, plus production fit. While any check fails, `export` won't write the plan.

Each stage gets its own page. It shows what went in and what came out, with a chart and the reasons behind each choice.

To compare the original process with this one, open `docs/process.html` in a browser.

## Setup details

ffmpeg lets Claude watch videos and make first cuts. Vale (3.24 or later) runs the writing check. `setup.sh` installs both where it can. On Linux and Intel Macs it puts a prebuilt Vale binary in `~/.local/bin`, because Homebrew there builds it from source in about 20 minutes. On Apple Silicon it uses Homebrew. On Windows, install them from ffmpeg.org and vale.sh.

If Claude Code doesn't see the skills (it happens when a clone drops symlinks, mostly on Windows), run `./wma doctor --fix`. `init` does this on its own too.

For full setup, which tools to connect, and what to do without them, read [docs/setup.md](docs/setup.md). Check your setup any time with `./wma doctor`.

The pages follow videomaven.com's branding (paper and ink with pale green highlights, Figtree, and a squared all-caps display face), set up with the `design-taste-frontend` skill (tasteskill). The styles live in `engine/theme.py`. Install the skill itself only to restyle, with `./setup.sh --design`. Figtree and Bruno Ace (in place of the site's licensed display face) ship in the repo under their OFL licenses. Both are embedded in each page, which keeps the pages looking the same offline.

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

| File | What's in it |
| --- | --- |
| `journey.html` | The map of the run, rebuilt after each step (your WMA page's home) |
| `handoff.html` | What to do next once the script is approved |
| `visuals/pop.html` | Optional. How to make the video land harder, each change with its evidence |
| `visuals/<stage>.html` | A summary of each stage and the choices made |
| `style.json` | The one video to copy, its measured shots, and any borrowed elements, from checkpoint 3b |
| `research/watch/<video>/` | Frames, a contact sheet, cut timings, the shot list, the transcript, and `findings.json` (hook, beats, what worked) for each video |
| `visuals/videos.html` | Each video the run found, playable in the browser, plus the cuts that came back |
| `visuals/research.html` and `research/activity.csv` | Each search and scrape, by source, with links |
| `visuals/matrix.html` | The opportunity matrix, where each angle sits and what backs it |
| `visuals/scoring.html` | The ranking of the angles, factor by factor |
| `visuals/scorecard.html` | Each concept scored on eight criteria, with a verdict, before any video |
| `visuals/report.html` and `research/{ranking,video-reviews,cells,picks,sources}.csv` | Each video's labels and why it did or didn't count, plus each concept's gaps and the duplicates caught |
| `comments.jsonl` | The comments left on the pages, with Claude's replies |
| `research/findings.md` and `visuals/findings.html` | What the videos taught us, video by video, and the patterns across them |
| `research/skill-rules.md` | The pass or fail table for the meta-ad-concepts and meta-ad-copy rules |
| `reviews/<checkpoint>.html` | A decision page per checkpoint |
| `research/` | Primary research, the ads audit, where competitors lose, where you win, evidence, and ranked angles |
| `research/listening.md` | Which groups of people talk about the problem, including new ones |
| `concepts.json` | Five to 10 distinct concepts you can produce |
| `videoclaw-brief.md` | The brief VideoClaw acts on, with one concept and the video to copy, with a shot-by-shot remake map, the script wording, and the skill to apply |
| `scripts/<concept>.md` | Buyer words, five hooks, a script in the order of persuasion, proof, objections answered, and five versions each of primary text, headline, and description |
| `cuts/` | The video VideoClaw returns or, if you film, captioned first cuts in 9:16 and 4:5 |
| `plan.md` | All of the above in one document |

## Commands

| Command | What it does |
| --- | --- |
| `doctor` | Checks your setup and says what's missing |
| `init RUN --brand --offer` | Starts a run with starter files and opens your WMA page |
| `open RUN [PAGE]` | Opens your WMA page in the browser, and starts it if needed |
| `serve RUN` | Runs the page in this terminal until you stop it with Ctrl+C |
| `final RUN` | Final review of the finished plan, with the skill rules, the four Vale layers, the brief, and production fit. `export` runs it and refuses while anything fails |
| `handoff RUN` | Builds the what-to-do-next page |
| `pop RUN` | Optional recommendations to make the video land harder, measured against the references, plus Claude's own from `pop.json` |
| `next RUN` | Where you are, what happens next, and what you need to do |
| `status RUN` | Each stage by phase, with where you come in |
| `journey RUN` | Rebuilds the map |
| `rules RUN` | Checks concepts and scripts against the meta-ad-concepts and meta-ad-copy rules. `done` won't close those stages until they pass |
| `videos RUN` | The video gallery, grouped by where each video came from, plus our cuts |
| `searched RUN --source S --what W --query Q --found N` | Logs a search or scrape so it shows on the research page (`--usd` logs the cost too) |
| `research RUN` | The research activity page, with each source, what it turned up, and each search |
| `score RUN` | Ranks angles with each factor shown, and writes `ranking.csv` and the scoring page |
| `matrix RUN` | The opportunity matrix, buyer group by awareness, plus format by hook for the top angles |
| `report RUN` | The research report page and its CSVs |
| `scorecard RUN` | Scores each concept on eight criteria before any video is made |
| `videoreview RUN [--prompt ID]` | The ten-question video review. Prints the request, or checks each review |
| `seen RUN LINK` | Says whether an ad or post is already in the run. Check before paying |
| `cache RUN KIND KEY [VALUE]` | Looks up or saves something already paid for, such as an Atria advertiser ID |
| `comments RUN` | Lists the comments left on the pages. Answer one with `--resolve ID --reply "..."` |
| `findings RUN` | What the videos taught us, with hooks, beats, the strongest beat, what to copy, and the patterns |
| `watch VIDEO --out DIR` | Frames, a contact sheet, cut timings, and audio, so Claude watches the video itself |
| `visual RUN STAGE` | Builds a stage's summary page from `visuals/STAGE.json` |
| `style RUN [--check]` | Checks the reference board, or writes `style.json` from the checkpoint 3b picks |
| `done RUN STAGE` | Marks a step done (blocked past undecided checkpoints) |
| `review RUN cpN` | Builds the decision page from `RUN/proposals/cpN.json` and opens it |
| `decide RUN cpN --approve --picks C1,C4 --notes "why"` | Records a decision (or `--reject`, or a decision file) |
| `reopen RUN STAGE` | Sends a stage back |
| `cost RUN --provider --tool --usd` | Logs a paid data call |
| `adfit competitor-ads.csv --named competitors.md` | Keeps only competitor ads that fit the ICP and niche |
| `audit ads-export.csv` | Scores your own ads and finds the best and worst against your baseline |
| `themes reviews.csv` | Sorts competitors' negative reviews by theme |
| `themes own-reviews.csv --positive` | Sorts your positive reviews by theme |
| `listen listening.csv --known ...` | Shows which groups talk about the problem and which are new |
| `spotcheck video-labels.csv` | A random sample of AI labels for the reviewer. `--score` reports accuracy |
| `brief RUN brief.json` | Writes the VideoClaw brief |
| `production [profile.json]` | The production questions, or the limits to give the AI |
| `feasible concepts.json profile.json` | Flags concepts you can't produce |
| `diversity concepts.json` | Runs the concept diversity test |
| `lint script.md` | Runs the Vale writing check on a script |
| `edit RUN cutlist.json` | Cuts real footage into captioned 9:16 and 4:5 videos |
| `export RUN` | Builds `plan.md` |

## Skills

| Skill | Use |
| --- | --- |
| `ad-engine` | Guides the whole WMA run, step by step |
| `social-listening` | Layer one, open listening on Reddit and Google with no ICP filter |
| `customer-research` | Customer interviews and sales calls (won, lost, and stalled) |
| `own-ads-audit` | Your own campaigns, videos, and performance |
| `competitor-reviews` | Where competitors lose and where you win |
| `opportunity-research` | Layer two, which enriches known ICPs with keywords in the ICP's words (DataForSEO), Reddit, competitor ads sorted for ICP fit (Meta Ad Library, Atria, Gemini), outlier videos (Sandcastles), video review with spot checks, and ranking |
| `choose-test` | Shortlist, pick one, and write the VideoClaw brief |
| `watch-video` | Gets the actual video (connector, Claude in Chrome, or your upload) and goes through it frame by frame. Never asks you to describe one |
| `reference-board` | Eight to 12 styles to copy, plus videos strong on one element, for the pick at checkpoint 3b |
| `meta-ad-concepts` | Building blocks and the concept matrix |
| `meta-ad-copy` | Hooks, scripts, and ad copy |
| `script-lint` | The Vale writing check, layer by layer |
| `video-edit` | First cuts from real footage |
| `organic-content` | Organic content from the same research |

## Writing check (Vale)

[Vale](https://vale.sh) checks each line people hear or read with four linters, in this order.

1. **ai-tells** is the base layer. It catches fingerprints of AI writing.
2. **Fiction** is the storytelling layer. It asks you to show a thing instead of naming it.
3. **Voices**, with the **Human** voice, is the spoken-feel layer. It cuts hedging, puffery, and stock tics.
4. **AvoidAIWriting** is the safety net for common AI patterns, with few false positives.

## Sources for the Meta skills

meta-ad-concepts and meta-ad-copy are built from six videos.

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

Run `./examples/demo.sh && ./wma open runs/demo` to see a made-up coffee brand go through all 28 stages with each answer pre-filled. It asks you nothing. To do it for real, open the folder in Claude Code and say **run this**.

## Tests

```bash
python -m pytest -q
```
