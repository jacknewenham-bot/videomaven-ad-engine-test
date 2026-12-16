#!/usr/bin/env bash
# Walk the whole engine with the fictional coffee brand, so you can see every step work.
# Writes to runs/demo (git ignores runs/). Safe to run again.
set -e
cd "$(dirname "$0")/.."
RUN=runs/demo
S=examples/sample
E="python3 -m engine"
rm -rf "$RUN"

$E init "$RUN" --brand "Harbor Roast (demo)" --offer "First bag free, then \$18 a bag" >/dev/null
cp "$S/brand.md" "$RUN/brand.md"
cp "$S/production.json" "$RUN/production.json"
cp "$S"/research/*.csv "$RUN/research/"
cp "$S/concepts.json" "$RUN/concepts.json"
cp "$S/scripts/C1.md" "$RUN/scripts/C1.md"
step () { $E done "$RUN" "$1" >/dev/null; echo "  done: $1"; }
decide () { out=$($E decide "$RUN" "$1" --approve --picks "$2" --reviewer demo --notes "$3"); echo "  ${out%%$'\n'*}"; }

echo "== 1. Kickoff"
step kickoff
$E production "$RUN/production.json" | head -3
step production

echo "== 2. Research"
step primary-research
$E audit "$RUN/research/ads-export.csv" --out "$RUN/research/ads-audit.md"
step ads-audit
step competitors
$E themes "$RUN/research/reviews.csv" --out "$RUN/research/complaints.md"
step reviews
$E themes "$RUN/research/own-reviews.csv" --positive --out "$RUN/research/wins.md"
step own-reviews
step building-blocks

echo "== 3. Strategy"
decide cp1 "A1,A2" "Espresso owners and remote workers match the calls"
step plan
$E cost "$RUN" --provider treg --tool keyword-volume --usd 0.02 --note "demo"
step evidence
decide cp2 "" "References fine for a demo"
$E score "$RUN/research/angles.csv" --top 3
step rank

echo "== 4. Concepts"
$E feasible "$RUN/concepts.json" "$RUN/production.json" | head -3
step concepts
cp "$S/proposals/cp3.json" "$RUN/proposals/cp3.json"
$E review "$RUN" cp3
decide cp3 "C1,C4,C2" "Strongest proof and buyer evidence"

echo "== 5. Scripts"
step assets
step copy
if command -v vale >/dev/null 2>&1; then $E lint "$RUN/scripts/C1.md" || true; else echo "  (Vale not installed: lint skipped)"; fi
step lint
decide cp4 "C1" "Read aloud, hook lands"

echo "== 6. Video"
if command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -v error -y -f lavfi -i testsrc=size=1920x1080:rate=30 -f lavfi -i sine=frequency=330:sample_rate=48000 -t 4 -shortest "$RUN/footage/hook.mp4"
  ffmpeg -v error -y -f lavfi -i smptebars=size=1080x1920:rate=30 -t 4 "$RUN/footage/proof.mp4"
  cat > "$RUN/cuts/C1.json" <<JSON
{"concept":"C1","clips":[{"file":"footage/hook.mp4","in":0,"out":3,"caption":"Check the roast date on your coffee"},{"file":"footage/proof.mp4","in":0,"out":3,"caption":"Ours was roasted yesterday"}]}
JSON
  step record
  $E edit "$RUN" "$RUN/cuts/C1.json"
else
  step record
  echo "  (ffmpeg not installed: first cut skipped)"
fi
step edit
decide cp5 "C1" "Hook lands with sound off"

echo "== 7. Launch"
step launch
decide cp6 "C1" "Beats the audit baseline"

$E export "$RUN"
echo
echo "Open $RUN/journey.html (the map), $RUN/reviews/cp3.html (a decision page), and $RUN/plan.md."
