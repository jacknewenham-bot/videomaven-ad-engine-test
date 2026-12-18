#!/usr/bin/env bash
# One-time setup. Works on macOS and Linux; on Windows run it from Git Bash.
# Add --design to also install the design-taste-frontend skill (optional, 40 MB).
set -e
cd "$(dirname "$0")"

PY=python3; command -v python3 >/dev/null 2>&1 || PY=python
if ! command -v $PY >/dev/null 2>&1; then echo "Python 3.10 or later is needed: https://www.python.org/downloads/"; exit 1; fi
echo "1. Python: $($PY --version)"

echo "2. Vale (the four writing checks)"
vale_binary() {
  # Prebuilt Vale 3.24.0 from GitHub: seconds, no compiler. Used on Linux, and on Intel Macs where Homebrew now builds from source.
  os=$(uname -s); arch=$(uname -m)
  case "$os" in Linux) os=Linux;; Darwin) os=macOS;; *) return 1;; esac
  case "$arch" in x86_64) arch=64-bit;; aarch64|arm64) arch=arm64;; *) return 1;; esac
  curl -sL "https://github.com/errata-ai/vale/releases/download/v3.24.0/vale_3.24.0_${os}_${arch}.tar.gz" | tar -xz vale 2>/dev/null || return 1
  mkdir -p "$HOME/.local/bin" && mv vale "$HOME/.local/bin/vale" && export PATH="$HOME/.local/bin:$PATH"
  echo "   Installed Vale 3.24.0 to ~/.local/bin. Add this to your shell profile if it isn't there: export PATH=\"\$HOME/.local/bin:\$PATH\""
}
if ! command -v vale >/dev/null 2>&1; then
  if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ] && command -v brew >/dev/null 2>&1; then
    HOMEBREW_NO_AUTO_UPDATE=1 brew install vale || vale_binary || echo "   Couldn't install Vale. See https://vale.sh/docs/install, then run this again."
  elif command -v curl >/dev/null 2>&1; then
    vale_binary || echo "   Couldn't download Vale. Install it from https://vale.sh/docs/install, then run this again."
  else echo "   Install Vale 3.24.0 or later from https://vale.sh/docs/install, then run this again."; fi
fi
if command -v vale >/dev/null 2>&1; then
  echo "   Syncing ai-tells, Fiction, Voices, and AvoidAIWriting..."
  vale sync || vale sync || echo "   vale sync failed (offline?). Run it again later, or: python -m engine doctor --fix"
fi

echo "3. ffmpeg (watching videos, first cuts)"
if ! command -v ffmpeg >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then HOMEBREW_NO_AUTO_UPDATE=1 brew install ffmpeg
  elif command -v apt-get >/dev/null 2>&1; then sudo apt-get install -y ffmpeg || echo "   Install ffmpeg: https://ffmpeg.org/download.html"
  elif command -v winget >/dev/null 2>&1; then winget install --id Gyan.FFmpeg -e || echo "   Install ffmpeg: https://ffmpeg.org/download.html"
  else echo "   Install ffmpeg (https://ffmpeg.org/download.html)."; fi
fi

echo "4. Test tools"
$PY -m pip install --quiet --user pytest 2>/dev/null || $PY -m pip install --quiet --break-system-packages pytest 2>/dev/null || echo "   Couldn't install pytest. Tests are optional."

if [ "${1:-}" = "--design" ]; then
  echo "5. Design skill (tasteskill, for restyling the run's pages)"
  if command -v npx >/dev/null 2>&1; then
    npx -y skills add Leonxlnx/taste-skill -y >/dev/null 2>&1 && echo "   Installed design-taste-frontend." || echo "   Couldn't install it. The pages don't need it."
  else echo "   Node not found. Optional: npx skills add Leonxlnx/taste-skill"; fi
fi

echo "6. Skills and setup check"
$PY -m engine doctor --fix

echo
echo "Next: open this folder in Claude Code and say:  run this   (starts your WMA run)"
echo "Claude asks for your brand and offer, then guides you through every step."
echo "(Just looking? ./examples/demo.sh shows a finished example. It asks nothing.)"
