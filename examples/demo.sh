#!/usr/bin/env bash
# Walk the whole engine with the fictional coffee brand, so you can see every step work.
# Writes to runs/demo (git ignores runs/). Safe to run again.
set -e
cd "$(dirname "$0")/.."
RUN=runs/demo
S=examples/sample
rm -rf "$RUN"

python3 -m engine init "$RUN" --brand "Harbor Roast (demo)" --offer "First bag free, then \$18 a bag"
cp "$S/brand.md" "$RUN/brand.md"
cp "$S/production.json" "$RUN/production.json"
cp "$S"/research/*.csv "$RUN/research/"
cp "$S/concepts.json" "$RUN/concepts.json"
cp "$S/scripts/C1.md" "$RUN/scripts/C1.md"

decide () {  # checkpoint, picks (json list), reason
  printf '{"checkpoint":"%s","reviewer":"demo","approve":true,"picks":%s,"notes":"%s"}' "$1" "$2" "$3" > "$RUN/decisions/$1.json"
  python3 -m engine decide "$RUN" "$1" "$RUN/decisions/$1.json"
}

echo; echo "== Research inputs"
python3 -m engine done "$RUN" primary-research
python3 -m engine audit "$RUN/research/ads-export.csv" --out "$RUN/research/ads-audit.md"
python3 -m engine done "$RUN" ads-audit
python3 -m engine done "$RUN" competitors
python3 -m engine themes "$RUN/research/reviews.csv" --out "$RUN/research/complaints.md"
python3 -m engine done "$RUN" reviews
python3 -m engine themes "$RUN/research/own-reviews.csv" --positive --out "$RUN/research/wins.md"
python3 -m engine done "$RUN" own-reviews
python3 -m engine done "$RUN" building-blocks
decide cp1 '["A1","A2"]' "Espresso owners and remote workers match the calls"

echo; echo "== Evidence and ranking"
python3 -m engine done "$RUN" plan
python3 -m engine done "$RUN" evidence
decide cp2 '[]' "References fine for a demo"
python3 -m engine score "$RUN/research/angles.csv" --top 3
python3 -m engine done "$RUN" rank
python3 -m engine production "$RUN/production.json"
python3 -m engine done "$RUN" production
python3 -m engine diversity "$RUN/concepts.json" | head -12
python3 -m engine feasible "$RUN/concepts.json" "$RUN/production.json"
python3 -m engine done "$RUN" concepts

echo; echo "== Checkpoint 3 decision page"
cp "$S/proposals/cp3.json" "$RUN/proposals/cp3.json"
python3 -m engine review "$RUN" cp3
decide cp3 '["C1","C4","C2"]' "Strongest proof and buyer evidence"

echo; echo "== Scripts"
python3 -m engine done "$RUN" assets
python3 -m engine done "$RUN" copy
if command -v vale >/dev/null 2>&1; then python3 -m engine lint "$RUN/scripts/C1.md" || true; else echo "(Vale not installed: lint skipped)"; fi
python3 -m engine done "$RUN" lint
decide cp4 '["C1"]' "Read aloud, hook lands"
python3 -m engine done "$RUN" record
python3 -m engine done "$RUN" launch
decide cp5 '["C1"]' "Beats the audit baseline"

echo; echo "== Plan"
python3 -m engine export "$RUN"
python3 -m engine status "$RUN" | tail -1
echo "Open $RUN/plan.md and $RUN/reviews/cp3.html to see the output."
