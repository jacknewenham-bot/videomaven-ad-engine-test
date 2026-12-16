"""Check that everything a run needs is in place, and say what to do if not."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALE_MIN = (3, 24, 0)


def _vale_version():
    vale = shutil.which("vale")
    if not vale:
        return None
    try:
        out = subprocess.run([vale, "--version"], capture_output=True, text=True, timeout=10).stdout
        nums = [int(x) for x in out.strip().split()[-1].lstrip("v").split(".")[:3]]
        return tuple(nums)
    except Exception:
        return (0, 0, 0)


def checks() -> list:
    """Return (status, item, detail) rows. status is ok, warn, or fail."""
    rows = []
    py = sys.version_info
    rows.append(("ok" if py >= (3, 10) else "fail", "Python 3.10+", f"found {py.major}.{py.minor}" + ("" if py >= (3, 10) else ". Install Python 3.10 or later.")))

    v = _vale_version()
    if v is None:
        rows.append(("warn", "Vale (writing check)", "not installed. Run ./setup.sh, or see docs/setup.md. Scripts can still be written; the lint step will be skipped."))
    elif v < VALE_MIN:
        rows.append(("warn", "Vale (writing check)", f"found {'.'.join(map(str, v))}, need 3.24.0 or later. Update it."))
    else:
        styles = [p.name for p in (ROOT / "styles").iterdir() if p.is_dir()] if (ROOT / "styles").exists() else []
        missing = [s for s in ("ai-tells", "Fiction", "Voices", "AvoidAIWriting") if s not in styles]
        rows.append(("ok" if not missing else "warn", "Vale (writing check)", "styles synced" if not missing else f"run 'vale sync' (missing: {', '.join(missing)})"))

    rows.append(("ok" if shutil.which("treg") else "warn", "Treg CLI (keywords, Reddit, reviews, video review)",
                 "found" if shutil.which("treg") else "not found. Optional: install from treg.to, or connect the Treg connector in Claude. Without it, research steps use manual exports."))
    rows.append(("ok" if shutil.which("ffmpeg") and shutil.which("ffprobe") else "warn", "ffmpeg (first cut)",
                 "found" if shutil.which("ffmpeg") else "not found. Needed for the first cut: brew install ffmpeg. Without it, an editor cuts from the script."))
    rows.append(("ok" if shutil.which("git") else "warn", "git", "found" if shutil.which("git") else "not found. Needed to pull updates."))
    rows.append(("ok" if (ROOT / ".claude" / "skills" / "ad-engine").exists() else "fail", "Skills linked for Claude Code",
                 "found" if (ROOT / ".claude" / "skills" / "ad-engine").exists() else "missing .claude/skills. Re-clone the repo (symlinks must be enabled)."))
    rows.append(("info", "Connectors in Claude", "Atria (ad accounts, ad library) and Sandcastles (organic outliers) are checked inside Claude, not here. See docs/setup.md."))
    return rows


def report() -> int:
    marks = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL", "info": "INFO"}
    rows = checks()
    for status, item, detail in rows:
        print(f"{marks[status]}  {item}: {detail}")
    fails = [r for r in rows if r[0] == "fail"]
    print("\nReady to run." if not fails else "\nFix the FAIL items first.")
    return 1 if fails else 0
