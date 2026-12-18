"""Reuse what was already paid for. Look up before any paid call; save after it.

    python -m engine cache RUN atria-advertiser "Brand A"            -> the cached ID, or nothing
    python -m engine cache RUN atria-advertiser "Brand A" 123456     -> save it
    python -m engine cache RUN                                        -> list everything cached

Kept in RUN/research/cache.json. Use it for Atria advertiser IDs (resolve once per run),
search results you'd otherwise pull twice, and anything else that costs money to fetch.
"""

import json
import time
from pathlib import Path


def _path(folder) -> Path:
    return Path(folder) / "research" / "cache.json"


def load(folder) -> dict:
    p = _path(folder)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        return {}


def get(folder, kind: str, key: str):
    v = load(folder).get(kind, {}).get(key.strip().lower())
    return v.get("value") if isinstance(v, dict) else v


def put(folder, kind: str, key: str, value) -> None:
    data = load(folder)
    data.setdefault(kind, {})[key.strip().lower()] = {"value": value, "saved": time.strftime("%Y-%m-%d %H:%M")}
    p = _path(folder)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
