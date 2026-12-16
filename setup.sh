#!/usr/bin/env bash
# One-time setup: checks Python, installs Vale if possible, syncs the writing-check styles,
# installs pytest, and runs the setup check.
set -e
cd "$(dirname "$0")"

echo "1. Python"
if ! command -v python3 >/dev/null 2>&1; then
  echo "   Python 3.10+ is required. Install it from python.org, then run this again."
  exit 1
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || { echo "   Python 3.10+ is required."; exit 1; }
echo "   OK"

echo "2. Vale (writing check)"
if ! command -v vale >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "   Installing Vale with Homebrew..."
    brew install vale
  else
    echo "   Vale isn't installed and Homebrew isn't available."
    echo "   Install Vale 3.24.0 or later from https://vale.sh/docs/install, then run this again."
    echo "   (You can keep going without it; the lint step will be skipped.)"
  fi
fi
if command -v vale >/dev/null 2>&1; then
  echo "   Syncing ai-tells, Fiction, Voices, and AvoidAIWriting..."
  vale sync
fi

echo "3. ffmpeg (first cut)"
if ! command -v ffmpeg >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then brew install ffmpeg; else echo "   Install ffmpeg (https://ffmpeg.org) to build first cuts."; fi
fi

echo "4. Test tools"
python3 -m pip install --quiet --user pytest 2>/dev/null || python3 -m pip install --quiet --break-system-packages pytest 2>/dev/null || echo "   Couldn't install pytest. Tests are optional."

echo "5. Setup check"
python3 -m engine doctor

echo
echo "Try the demo:   ./examples/demo.sh"
echo "Start a brand:  python3 -m engine init runs/my-brand --brand \"My Brand\" --offer \"What we sell\""
