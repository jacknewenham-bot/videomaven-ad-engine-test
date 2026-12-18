"""Run Vale on the words people will hear or read, and nothing else.

From a brief written with the meta-ad-copy output format, this pulls the
Voiceover and On-screen text columns of the script table, plus every line under
the Primary text, Headline, and Description headings. Shot directions are skipped.
"""

import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

COPY_HEADINGS = ("primary text", "headline", "description", "hook")
SPOKEN_COLUMNS = ("voiceover", "on-screen text")


def _cells(line: str) -> list:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def extract(markdown: str) -> list:
    """Return (source_line_number, text) pairs worth linting."""
    out = []
    lines = markdown.splitlines()
    columns = None
    in_copy = False
    for n, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip().lower()
            in_copy = any(heading.startswith(h) for h in COPY_HEADINGS)
            columns = None
            continue
        if stripped.startswith("|"):
            cells = _cells(stripped)
            lowered = [c.lower() for c in cells]
            if any(c in SPOKEN_COLUMNS for c in lowered):
                columns = [i for i, c in enumerate(lowered) if c in SPOKEN_COLUMNS]
                continue
            if set(stripped.replace("|", "").strip()) <= set("-: "):
                continue
            if columns:
                for i in columns:
                    if i < len(cells) and cells[i]:
                        out.append((n, cells[i]))
            continue
        columns = None
        if in_copy and stripped:
            text = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", stripped).strip()  # drop the list marker, keep numbers in the line
            if text:
                out.append((n, text))
    return out


def parse_vale_json(raw: str, mapping: list) -> list:
    """Turn Vale's JSON output back into alerts on the original brief's lines."""
    data = json.loads(raw or "{}")
    alerts = []
    for _, items in data.items():
        for a in items:
            idx = a.get("Line", 1) - 1
            source_line = mapping[idx][0] if 0 <= idx < len(mapping) else None
            alerts.append({
                "line": source_line,
                "rule": a.get("Check", ""),
                "severity": a.get("Severity", ""),
                "message": a.get("Message", ""),
                "match": a.get("Match", ""),
            })
    return alerts


CONFIG = Path(__file__).resolve().parent.parent / ".vale.ini"


def run_vale(brief_path, config=None) -> list:
    config = str(config or CONFIG)  # the repo's config, whatever folder this runs from
    vale = shutil.which("vale")
    if not vale:
        raise RuntimeError("Vale is not installed. See README: Install Vale, then run 'vale sync'.")
    mapping = extract(Path(brief_path).read_text(encoding="utf-8"))
    if not mapping:
        return []
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tmp:
        tmp.write("\n".join(text for _, text in mapping) + "\n")
    result = subprocess.run(
        [vale, f"--config={config}", "--output=JSON", tmp.name],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    Path(tmp.name).unlink(missing_ok=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "Vale failed")
    return parse_vale_json(result.stdout, mapping)


def summarize(alerts: list) -> dict:
    by_package = Counter(a["rule"].split(".")[0] for a in alerts)
    by_severity = Counter(a["severity"] for a in alerts)
    return {"total": len(alerts), "by_package": dict(by_package), "by_severity": dict(by_severity)}
