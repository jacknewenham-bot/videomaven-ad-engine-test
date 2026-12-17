"""A simple log of every paid data call, so spend stays within the approved budget."""

import csv
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ["at", "provider", "tool", "usd", "note"]


def log(run_folder, provider: str, tool: str, usd: float, note: str = "") -> float:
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
