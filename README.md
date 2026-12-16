# Ad engine (test)

Buyer research in, a full ad plan and filmable scripts out. Works for any brand. A person approves every key decision.

Claude does the research and writing by following the skills. A small Python engine keeps the run in order, blocks work past unapproved checkpoints, builds the decision pages, runs the writing check, and assembles the plan.

See the process, with original vs proposed side by side: open `docs/process.html` in a browser.

## The flow

```mermaid
flowchart TD
  A[Primary research: customer interviews + sales call recordings] --> AA[Own ads audit: their campaigns, videos, performance]
  AA --> C{{You enter your direct competitors}}
  C --> D[Audit competitors' negative reviews: where they lose]
  D --> D2[Scrape your own reviews: where you win]
  D2 --> E[meta-ad-concepts: building blocks]
  E --> CP1{{Checkpoint 1: founder}}
  CP1 --> F[Plan the research]
  F --> G[Collect evidence: keywords, Reddit, competitor ads, outlier videos, video review]
  G --> CP2{{Checkpoint 2: ads expert}}
  CP2 --> H[Rank angles]
  H --> P{{Production check: on camera? voiceover? screen recordings?}}
  P --> I[meta-ad-concepts: concept matrix + diversity test + feasibility]
  I --> CP3{{Checkpoint 3: pick what to test}}
  CP3 --> J[Gather real assets]
  J --> K[meta-ad-copy: hooks, scripts, ad copy]
  K --> L[Vale: ai-tells, Fiction, Voices, AvoidAIWriting]
  L --> CP4{{Checkpoint 4: expert review}}
  CP4 --> M[Record and edit with real people]
  M --> N[Launch: one campaign per concept]
  N --> CP5{{Checkpoint 5: weekly results}}
  CP5 -.-> A
```

## What you get

- `plan.md`: checkpoint decisions, brand brief, building blocks, where competitors lose, where you win, the concept matrix, and every script.
- `scripts/<concept>.md`: on-camera questions, five hooks, a timed script, proof, objections answered, and five versions each of primary text, headline, and description.
- `reviews/<checkpoint>.html`: a decision page for each checkpoint.

## Own ads audit

Before planning anything new, the engine learns from what the brand already ran. Best: connect the ad account (Atria or Business Manager analyst access). Good: an Ads Manager export plus the video files (`templates/ads-export-checklist.md`). Extra only: an Ad Library link. `python -m engine audit` scores hook rate, hold rate, CTR, and cost per result, then flags winners and losers against the account's own medians.

## Production check

Before concepts are built, the founder answers what they can produce: people on camera, human voiceover, screen recordings, screenshots, existing footage, client clips, AI visuals, and filming time. The answers become `production.json`. The AI plans only what it allows, and `feasible` blocks any concept that needs something the brand can't make.

## Decision pages at every checkpoint

Each checkpoint gets a page the reviewer opens in a browser:

1. How the system got here, with counts
2. A score chart
3. Every option with its evidence, risks, and reasoning
4. Recommendations pre-ticked

The reviewer adjusts, adds a one-line reason, and downloads a decision file. Reasons are saved so later runs learn.

## Quick start

Needs Python 3.10 or later. The engine has no other dependencies.

```bash
git clone https://github.com/jacknewenham-bot/videomaven-ad-engine-test
cd videomaven-ad-engine-test
./setup.sh                 # installs Vale if it can, syncs styles, checks your setup
./examples/demo.sh         # walks every stage with a fictional brand
python -m engine init runs/my-brand --brand "My Brand" --offer "What we sell"
```

Fill in `runs/my-brand/brand.md`, then open the folder in Claude Code and say: "Run the ad-engine skill for runs/my-brand." Claude stops at each checkpoint and gives you a decision page to open.

Full setup, including which tools to connect and what to do without them: [docs/setup.md](docs/setup.md). Check your setup any time with `python -m engine doctor`.

## Writing check (Vale)

Four [Vale](https://vale.sh) packages check every line people hear or read:

1. **ai-tells**, the base layer: fingerprints of AI writing
2. **Fiction**, the storytelling layer: show it, don't tell it
3. **Voices** with the **Human** voice, the spoken-feel layer: no hedging, puffery, or stock tics
4. **AvoidAIWriting**, the safety net: common AI patterns, low false positives

Install Vale 3.24.0 or later, then:

```bash
vale sync
python -m engine lint examples/sample/scripts/C1.md
```

## Commands

| Command | What it does |
| --- | --- |
| `doctor` | Check your setup and say what's missing |
| `init RUN --brand --offer --market` | Start a run, with starter brand.md and production.json |
| `status RUN` | Show every stage and what's next |
| `done RUN STAGE` | Mark a step done (blocked past unapproved checkpoints) |
| `review RUN cpN` | Build the decision page from `RUN/proposals/cpN.json` |
| `decide RUN cpN decision.json` | Record the reviewer's decision |
| `reopen RUN STAGE` | Send a stage back |
| `audit ads-export.csv --out ads-audit.md` | Score their own ads: winners, losers, baseline |
| `themes reviews.csv --out complaints.md` | Competitors' negative reviews: where they lose |
| `themes own-reviews.csv --positive --out wins.md` | Your own positive reviews: where you win, in customers' words |
| `score angles.csv` | Rank angles |
| `diversity concepts.json` | Run the concept diversity test |
| `production [profile.json]` | Show the production questions, or the limits to give the AI |
| `feasible concepts.json profile.json` | Flag concepts the brand can't produce |
| `lint script.md` | Run the four Vale layers on a script |
| `export RUN` | Build `RUN/plan.md` |

## Skills

| Skill | Use |
| --- | --- |
| `ad-engine` | The whole process, in order |
| `customer-research` | Primary research: customer interviews and sales calls (won, lost, and stalled) |
| `own-ads-audit` | Their own campaigns, videos, and performance |
| `competitor-reviews` | Review audit: competitors' negative reviews and your own positive ones |
| `opportunity-research` | Keywords (DataForSEO), Reddit, competitor ads (Meta Ad Library, Atria), outlier videos (Sandcastles), video review (Gemini), ranking |
| `meta-ad-concepts` | Building blocks and the concept matrix |
| `meta-ad-copy` | Hooks, scripts, and ad copy |
| `script-lint` | The Vale loop |
| `organic-content` | Organic content from the same research |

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
