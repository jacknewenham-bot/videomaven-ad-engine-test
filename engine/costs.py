"""A simple log of every paid data call, so spend stays within the approved budget."""

import csv
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ["at", "provider", "tool", "usd", "note"]


def budget(run_folder):
    """The approved data budget in USD, or None when none was set."""
    import json
    sp = Path(run_folder) / "state.json"
    try:
        b = json.loads(sp.read_text(encoding="utf-8")).get("budget") if sp.exists() else None
    except ValueError:
        b = None
    return float(b) if b not in (None, "") else None


def check(run_folder, usd: float) -> None:
    """Refuse a paid call that would take the run past its approved budget."""
    cap = budget(run_folder)
    if cap is not None and total(run_folder) + float(usd) > cap + 1e-9:
        raise ValueError(f"Over the approved budget: ${total(run_folder):.2f} spent of ${cap:.2f}, and this call costs ${float(usd):.2f}. "
                         f"Ask for a higher budget first (./wma budget {run_folder} --usd NEW), or skip the call.")


def log(run_folder, provider: str, tool: str, usd: float, note: str = "") -> float:
    check(run_folder, usd)
    path = Path(run_folder) / "costs.csv"
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "provider": provider, "tool": tool, "usd": f"{float(usd):.4f}", "note": note})
    return total(run_folder)


def total(run_folder) -> float:
    path = Path(run_folder) / "costs.csv"
    if not path.exists():
        return 0.0
    with path.open(newline="", encoding="utf-8") as f:
        return round(sum(float(r["usd"] or 0) for r in csv.DictReader(f)), 4)
