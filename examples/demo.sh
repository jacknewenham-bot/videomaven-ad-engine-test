#!/usr/bin/env bash
# Walk the whole engine with the fictional coffee brand, so you can see every step work.
# Writes to runs/demo (git ignores runs/). Safe to run again.
# Default: VideoClaw makes the video (nothing to film). MAKER=film ./examples/demo.sh walks the filming path.
set -e
export ENGINE_NO_DASHBOARD=1  # the demo builds pages only; './wma open runs/demo' shows them
cd "$(dirname "$0")/.."
RUN=runs/demo
S=examples/sample
E="python3 -m engine"
rm -rf "$RUN"

$E init "$RUN" --brand "Harbor Roast (demo)" --offer "First bag free, then \$18 a bag" >/dev/null
cp "$S/brand.md" "$RUN/brand.md"
MAKER="${MAKER:-videoclaw}"
python3 -c "import json,sys; p=json.load(open('$S/production.json')); p['maker']='$MAKER'; json.dump(p, open('$RUN/production.json','w'), indent=2)"
echo "=================================================================="
echo "  DEMO: a made-up coffee brand with every answer pre-filled."
echo "  Nothing here is your run. It shows what a finished WMA run looks like."
echo "=================================================================="
python3 -c "import json; p='$RUN/state.json'; d=json.load(open(p)); d['demo']=True; json.dump(d, open(p,'w'), indent=2)"
echo "Who makes the video: $MAKER"
cp "$S"/research/*.csv "$RUN/research/"
cp "$S/concepts.json" "$RUN/concepts.json"
cp "$S/research/labels.json" "$S/research/complaint-themes.json" "$RUN/research/"
cp "$S/scorecard.json" "$RUN/scorecard.json"
cp "$S/scripts/C1.md" "$RUN/scripts/C1.md"
cp "$S/brief.json" "$RUN/brief.json"
cp "$S"/research/*.md "$RUN/research/"
cp "$S/assets.md" "$RUN/assets.md"
mkdir -p "$RUN/visuals" && cp "$S"/visuals/*.json "$RUN/visuals/"
mkdir -p "$RUN/research/watch" && cp -r "$S"/watch/* "$RUN/research/watch/"
if command -v ffmpeg >/dev/null 2>&1; then
  # Stand-in clips for the reference videos (a real run keeps the actual files), so every page can play them.
  hz=300
  for d in "$RUN"/research/watch/*/; do
    id=$(basename "$d"); secs=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('seconds',15)))" "$d/cuts.json"); hz=$((hz+40))
    ffmpeg -v error -y -f lavfi -i "testsrc2=size=540x960:rate=24" -f lavfi -i "sine=frequency=$hz" -t "$secs" -shortest -pix_fmt yuv420p "$d/video.mp4"
    ffmpeg -v error -y -i "$d/video.mp4" -vf "fps=1,scale=180:-2,tile=6x4:padding=4:margin=4:color=white" -frames:v 1 -q:v 5 "$d/sheet.jpg"
    mkdir -p "$d/frames" && ffmpeg -v error -y -i "$d/video.mp4" -vf "fps=1,scale=360:-2" -frames:v 3 -q:v 5 "$d/frames/f_%03d.jpg"
  done
fi
step () { if [ -n "$2" ]; then $E done "$RUN" "$1" --skip "$2" >/dev/null; else $E done "$RUN" "$1" >/dev/null; fi; echo "  done: $1"; }
decide () { out=$($E decide "$RUN" "$1" --approve --picks "$2" --reviewer demo --notes "$3"); echo "  ${out%%$'\n'*}"; }

echo "== 1. Kickoff"
step kickoff
$E production "$RUN/production.json" | head -3
step production

echo "== 2. Research"
$E searched "$RUN" --source Reddit --what "open listening" --query "espresso tastes flat" --found 4 --url "https://www.reddit.com/search/?q=espresso+tastes+flat" >/dev/null
$E searched "$RUN" --source Google --what "open listening" --query "coffee for the whole office" --found 2 >/dev/null
$E listen "$RUN/research/listening.csv" --known "home espresso owner,remote worker" --out "$RUN/research/listening.md"
step listening
step primary-research
$E audit "$RUN/research/ads-export.csv" --out "$RUN/research/ads-audit.md"
step ads-audit
step competitors
$E searched "$RUN" --source Trustpilot --what "competitor reviews" --query "Brand A, Brand B" --found 6 --usd 0.04 --provider treg --tool review-scraper >/dev/null
$E searched "$RUN" --source "Trustpilot and Google" --what "your reviews" --query "Harbor Roast" --found 4 >/dev/null
$E themes "$RUN/research/reviews.csv" --themes "$RUN/research/complaint-themes.json" --out "$RUN/research/complaints.md"
step reviews
$E themes "$RUN/research/own-reviews.csv" --positive --out "$RUN/research/wins.md"
step own-reviews
step building-blocks

echo "== 3. Strategy"
cp "$S/proposals/cp1.json" "$RUN/proposals/cp1.json"; $E review "$RUN" cp1 >/dev/null
decide cp1 "A1,A2" "Espresso owners and remote workers match the calls"
step plan
$E cost "$RUN" --provider treg --tool keyword-volume --usd 0.02 --note "demo"
$E searched "$RUN" --source "Meta Ad Library" --what "competitor ads, by keyword" --query "fresh coffee beans subscription" --found 3 --url "https://www.facebook.com/ads/library/" >/dev/null
$E searched "$RUN" --source DataForSEO --what "search volume" --query "4 buyer groups, 12 terms" --found 12 --usd 0.02 --provider treg --tool keyword-volume >/dev/null
$E searched "$RUN" --source Sandcastles --what "organic outliers, 5x or more" --query "home espresso, coffee subscription" --found 6 >/dev/null
$E adfit "$RUN/research/competitor-ads.csv" --named "$RUN/research/competitors.md" --out "$RUN/research/competitor-ads.md"
$E spotcheck "$RUN/research/video-labels.csv" --out "$RUN/research/spotcheck.csv" --seed 1 | head -1
step evidence
cp "$S/proposals/cp2.json" "$RUN/proposals/cp2.json"; $E review "$RUN" cp2 >/dev/null
decide cp2 "R1,R2,R3,R4,K1,K2" "Nine of ten labels held; stale beans first"
$E score "$RUN" --top 3 --explain
step rank

echo "== 4. Concepts"
$E feasible "$RUN/concepts.json" "$RUN/production.json" | head -3
step concepts

echo "== 5. Choose what to test"
$E scorecard "$RUN"
step shortlist
cp "$S/proposals/cp3.json" "$RUN/proposals/cp3.json"
$E review "$RUN" cp3
decide cp3 "C1" "Strongest proof and buyer evidence"
cp "$S/proposals/cp3b.json" "$RUN/proposals/cp3b.json"
$E style "$RUN" --check
step references
$E review "$RUN" cp3b
decide cp3b "S1,CA1" "Closest to our best ad, and the captions read with sound off"
$E brief "$RUN" "$RUN/brief.json"
$E report "$RUN" | head -2
step brief

echo "== 6. Scripts"
if [ "$MAKER" = "videoclaw" ]; then step brand-assets; else step assets; fi
step copy
if command -v vale >/dev/null 2>&1; then
  $E lint "$RUN/scripts/C1.md" || { echo "Lint failed. Fix the script before marking the stage done."; exit 1; }
  step lint
else
  echo "  (Vale not installed: the writing check is skipped in the demo. Install it with ./setup.sh.)"
  step lint "demo: Vale isn't installed on this machine"
fi
cp "$S/proposals/cp4.json" "$RUN/proposals/cp4.json"; $E review "$RUN" cp4 >/dev/null
decide cp4 "C1" "Read aloud, hook lands"

echo "== 7. Video"
if [ "$MAKER" = "videoclaw" ]; then
  echo "  (VideoClaw makes it: record and first cut not needed)"
  if command -v ffmpeg >/dev/null 2>&1; then
    # Stand-in for the video VideoClaw returns, so cp5 can compare it with the source.
    ffmpeg -v error -y -f lavfi -i testsrc=size=1080x1920:rate=30 -f lavfi -i sine=frequency=330 -t 15 -shortest "$RUN/cuts/C1-videoclaw.mp4"
    $E watch "$RUN/cuts/C1-videoclaw.mp4" --out "$RUN/research/watch/C1-videoclaw" | head -1
    step videoclaw
  else
    step videoclaw "demo: no ffmpeg to make a stand-in video"
  fi
elif command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -v error -y -f lavfi -i testsrc=size=1920x1080:rate=30 -f lavfi -i sine=frequency=330:sample_rate=48000 -t 4 -shortest "$RUN/footage/hook.mp4"
  ffmpeg -v error -y -f lavfi -i smptebars=size=1080x1920:rate=30 -t 4 "$RUN/footage/proof.mp4"
  cat > "$RUN/cuts/C1.json" <<JSON
{"concept":"C1","clips":[{"file":"footage/hook.mp4","in":0,"out":3,"caption":"Check the roast date on your coffee"},{"file":"footage/proof.mp4","in":0,"out":3,"caption":"Ours was roasted yesterday"}]}
JSON
  $E watch "$RUN/footage/hook.mp4" --out "$RUN/research/watch/hook" | head -1
  step record
  $E edit "$RUN" "$RUN/cuts/C1.json"
  [ "$MAKER" = "both" ] && step videoclaw
  step edit
else
  step record "demo: no ffmpeg to make stand-in footage"
  echo "  (ffmpeg not installed: first cut skipped)"
  step edit "demo: no ffmpeg to cut a first draft"
fi
cp "$S/proposals/cp5.json" "$RUN/proposals/cp5.json"; $E review "$RUN" cp5 >/dev/null
decide cp5 "C1" "Matches the source shot for shot, hook lands with sound off"

echo "== 8. Launch"
step launch
cp "$S/proposals/cp6.json" "$RUN/proposals/cp6.json"; $E review "$RUN" cp6 >/dev/null
decide cp6 "C1" "Beats the audit baseline"

[ -f "$S/pop.json" ] && cp "$S/pop.json" "$RUN/pop.json"
$E pop "$RUN"
$E export "$RUN"
echo
echo "=================================================================="
echo "  Demo finished. To look around: ./wma open $RUN"
echo "  To start YOUR brand: open this folder in Claude Code and say: run this"
echo "=================================================================="
