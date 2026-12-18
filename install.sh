#!/usr/bin/env bash
# One-line install and start. Paste this in Terminal (macOS, Linux, or Git Bash on Windows):
#
#   curl -fsSL https://raw.githubusercontent.com/jacknewenham-bot/videomaven-ad-engine-test/main/install.sh | bash
#
# It clones the repo into ~/videomaven-ad-engine-test (or updates it), runs setup, then opens Claude Code
# in the folder with the run already started, so the first thing you see is Claude asking for your brand.
# Options:  --brand "My Brand" --offer "What the ads promote"   start that brand's run
#           --no-launch                                          install only, don't open Claude Code
set -e

REPO="https://github.com/jacknewenham-bot/videomaven-ad-engine-test"
DIR="${AD_ENGINE_DIR:-$HOME/videomaven-ad-engine-test}"
BRAND=""; OFFER=""; LAUNCH=1
while [ $# -gt 0 ]; do
  case "$1" in
    --brand) BRAND="$2"; shift 2;;
    --offer) OFFER="$2"; shift 2;;
    --dir) DIR="$2"; shift 2;;
    --no-launch) LAUNCH=0; shift;;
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
./setup.sh | grep -v "^Try the demo\|^Start a brand\|^Then open the folder"

SLUG=""
if [ -n "$BRAND" ]; then
  SLUG=$(printf '%s' "$BRAND" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//')
  if [ ! -d "runs/$SLUG" ]; then
    $PY -m engine init "runs/$SLUG" --brand "$BRAND" ${OFFER:+--offer "$OFFER"} >/dev/null
  fi
fi

RUN_REF="runs/${SLUG:-my-brand}"
if [ -n "$SLUG" ]; then
  PROMPT="Run the ad-engine skill for runs/$SLUG. Start with your first message, then the first question."
else
  PROMPT="Start an ad-engine run. Ask me for the brand name and the offer in one question, init the run under runs/, then follow the ad-engine skill from its first message."
fi

# Open Claude Code in the folder with the run started. stdin is the curl pipe, so hand Claude the terminal.
if [ "$LAUNCH" = 1 ] && command -v claude >/dev/null 2>&1 && ( : < /dev/tty ) 2>/dev/null; then
  say "Setup done. Opening Claude Code in $DIR ..."
  cd "$DIR" && exec claude "$PROMPT" < /dev/tty
fi

echo
echo "============================================================"
echo "  Installed in $DIR"
echo
if ! command -v claude >/dev/null 2>&1; then
  echo "  You need Claude Code to run it: https://claude.com/claude-code"
  echo "  Install it, then paste the same install line again. It will"
  echo "  open straight into your run."
else
  echo "  Next, two steps:"
  echo
  echo "  1.  cd \"$DIR\" && claude"
  echo "  2.  Say:  run this"
  echo
  echo "  Claude asks for your brand and offer, opens your run as a web"
  echo "  page, asks one question at a time, and stops for you to decide."
fi
echo "============================================================"
