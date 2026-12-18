#!/usr/bin/env bash
# One-line install. Paste this in Terminal (macOS, Linux, or Git Bash on Windows):
#
#   curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash
#
# It clones the repo into ~/videomaven-ad-engine-test (or updates it), runs setup, and tells you the
# one sentence to say in Claude Code. Add a brand to start a run straight away:
#
#   curl -fsSL .../install.sh | bash -s -- --brand "My Brand" --offer "What the ads promote"
set -e

REPO="https://github.com/jacknewenham-bot/videomaven-ad-engine-test"
DIR="${AD_ENGINE_DIR:-$HOME/videomaven-ad-engine-test}"
BRAND=""; OFFER=""
while [ $# -gt 0 ]; do
  case "$1" in
    --brand) BRAND="$2"; shift 2;;
    --offer) OFFER="$2"; shift 2;;
    --dir) DIR="$2"; shift 2;;
    *) shift;;
  esac
done

say() { printf '\n%s\n' "$*"; }

if ! command -v git >/dev/null 2>&1; then
  say "git is needed first. On a Mac, run: xcode-select --install   On Windows: https://git-scm.com/download/win"; exit 1
fi
PY=python3; command -v python3 >/dev/null 2>&1 || PY=python
if ! command -v $PY >/dev/null 2>&1; then
  say "Python 3.10 or later is needed: https://www.python.org/downloads/"; exit 1
fi

if [ -d "$DIR/.git" ]; then
  say "Updating $DIR"
  git -C "$DIR" pull --ff-only || say "Couldn't fast-forward. Your copy has local changes; keeping them."
else
  say "Installing into $DIR"
  git clone "$REPO" "$DIR"
fi

cd "$DIR"
./setup.sh

SLUG=""
if [ -n "$BRAND" ]; then
  SLUG=$(printf '%s' "$BRAND" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//')
  if [ ! -d "runs/$SLUG" ]; then
    $PY -m engine init "runs/$SLUG" --brand "$BRAND" ${OFFER:+--offer "$OFFER"} >/dev/null
  fi
fi

cat <<EOF

============================================================
  Installed. Two steps left, both in Terminal:

  1.  cd $DIR && claude

  2.  Then say to Claude Code:
      Run the ad-engine skill for runs/${SLUG:-my-brand}

  Claude asks the questions, does the work, opens your run as
  a web page, and stops for you at each checkpoint.
============================================================
EOF

if ! command -v claude >/dev/null 2>&1; then
  say "Claude Code isn't installed yet. Get it here first: https://claude.com/claude-code"
fi
