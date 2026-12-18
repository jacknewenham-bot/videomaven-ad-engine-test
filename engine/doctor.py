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
        out = subprocess.run([vale, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10).stdout
        nums = [int(x) for x in out.strip().split()[-1].lstrip("v").split(".")[:3]]
        return tuple(nums)
    except Exception:
        return (0, 0, 0)


def skills_missing() -> list:
    """Skills whose link under .claude/skills doesn't resolve to a SKILL.md."""
    out = []
    for src in sorted((ROOT / "skills").iterdir()):
        if src.is_dir() and (src / "SKILL.md").exists():
            link = ROOT / ".claude" / "skills" / src.name
            if not (link / "SKILL.md").exists():
                out.append(src.name)
    return out


def styles_missing() -> list:
    styles = [p.name for p in (ROOT / "styles").iterdir() if p.is_dir()] if (ROOT / "styles").exists() else []
    return [s for s in ("ai-tells", "Fiction", "Voices", "AvoidAIWriting") if s not in styles]


def fix_styles() -> str:
    """Re-run 'vale sync' when a package didn't download (a flaky network leaves a partial set)."""
    if _vale_version() is None or not styles_missing():
        return ""
    try:
        subprocess.run(["vale", "sync"], cwd=ROOT, capture_output=True, text=True, timeout=180)
    except Exception:
        pass
    left = styles_missing()
    return "Vale styles synced" if not left else f"Vale styles still missing ({', '.join(left)}): run 'vale sync' in {ROOT} when online"


def fix_skills() -> list:
    """Make every skill readable from .claude/skills: a symlink where the OS allows, else a copy."""
    import shutil as _sh
    done = []
    target_dir = ROOT / ".claude" / "skills"
    target_dir.mkdir(parents=True, exist_ok=True)
    for name in skills_missing():
        link = target_dir / name
        if link.exists() or link.is_symlink():
            if link.is_dir() and not link.is_symlink():
                _sh.rmtree(link)
            else:
                link.unlink()
        try:
            link.symlink_to(Path("..") / ".." / "skills" / name, target_is_directory=True)
            done.append(f"{name} (link)")
        except (OSError, NotImplementedError):
            _sh.copytree(ROOT / "skills" / name, link)
            done.append(f"{name} (copy)")
    return done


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
        missing = styles_missing()
        rows.append(("ok" if not missing else "warn", "Vale (writing check)", "styles synced" if not missing else f"run './wma doctor --fix' (missing: {', '.join(missing)})"))

    rows.append(("ok" if shutil.which("treg") else "warn", "Treg CLI (keywords, Reddit, reviews, video review)",
                 "found" if shutil.which("treg") else "not found. Optional: install from treg.to, or connect the Treg connector in Claude. Without it, research steps use manual exports."))
    rows.append(("ok" if shutil.which("whisper") else "info", "Transcriber (whisper)",
                 "found" if shutil.which("whisper") else "optional. For transcripts on this machine: pip install openai-whisper. Without it, Claude uses Atria's transcript or Gemini through Treg."))
    rows.append(("ok" if shutil.which("ffmpeg") and shutil.which("ffprobe") else "warn", "ffmpeg (first cut)",
                 "found" if shutil.which("ffmpeg") else "not found. Needed for the first cut: brew install ffmpeg. Without it, an editor cuts from the script."))
    rows.append(("ok" if shutil.which("git") else "warn", "git", "found" if shutil.which("git") else "not found. Needed to pull updates."))
    broken = skills_missing()
    rows.append(("ok" if not broken else "fail", "Skills linked for Claude Code",
                 "found" if not broken else f"{len(broken)} not readable ({', '.join(broken[:3])}{'...' if len(broken) > 3 else ''}). "
                 "Symlinks didn't survive the clone (common on Windows). Run: ./wma doctor --fix"))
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
