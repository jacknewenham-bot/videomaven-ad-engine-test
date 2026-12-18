"""Never count, watch, or pay for the same video twice.

    python -m engine seen RUN <url or id>   -> "new" or the watch id that already has it

Two keys per video:
- source: the Ad Library ID for Meta ads ("meta:123..."), else the post link without
  tracking (host and path, lower case). Aliases of the same ad collapse to one.
- sha256: the file's hash, written by `engine watch`. Two links to the same file match too.

`engine watch` refuses a file whose hash is already in the run, and names the earlier one.
Run `seen` before any paid pull or review.
"""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse


def canonical(source: str) -> str:
    s = str(source or "").strip()
    if not s:
        return ""
    if re.fullmatch(r"\d{8,}", s):
        return f"meta:{s}"
    if s.startswith("meta:"):
        return s.lower()
    u = urlparse(s if "://" in s else "https://" + s)
    host = (u.netloc or "").lower().removeprefix("www.").removeprefix("m.")
    if "facebook.com" in host and "ads/library" in u.path:
        q = parse_qs(u.query)
        if q.get("id"):
            return f"meta:{q['id'][0]}"
    m = re.search(r"/ads/archive/render_ad/?\?id=(\d+)|[?&]ad_archive_id=(\d+)", s)
    if m:
        return f"meta:{m.group(1) or m.group(2)}"
    path = u.path.rstrip("/").lower()
    return f"{host}{path}" if host else s.lower()


def file_hash(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _watch_dirs(watch_root: Path):
    return [d for d in sorted(watch_root.iterdir()) if d.is_dir()] if watch_root.is_dir() else []


def by_hash(watch_root, digest: str, skip=None):
    """The watch id that already holds this file, or None."""
    for d in _watch_dirs(Path(watch_root)):
        if skip and d.resolve() == Path(skip).resolve():
            continue
        c = d / "cuts.json"
        if c.exists():
            try:
                if json.loads(c.read_text(encoding="utf-8")).get("sha256") == digest:
                    return d.name
            except ValueError:
                continue
    return None


def seen(run_folder, source: str):
    """The watch id whose source matches, by canonical link or Ad Library ID, or None."""
    key = canonical(source)
    if not key:
        return None
    for d in _watch_dirs(Path(run_folder) / "research" / "watch"):
        for name in ("findings.json", "cuts.json"):
            p = d / name
            if not p.exists():
                continue
            try:
                j = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue
            for k in ("source", "aliases"):
                vals = j.get(k) or []
                vals = vals if isinstance(vals, list) else [vals]
                if any(canonical(v) == key for v in vals if v):
                    return d.name
    return None


def duplicates(run_folder) -> list:
    """[(kind, key, [watch ids])] for any source or file found more than once."""
    groups = {}
    for d in _watch_dirs(Path(run_folder) / "research" / "watch"):
        try:
            info = json.loads((d / "cuts.json").read_text(encoding="utf-8")) if (d / "cuts.json").exists() else {}
            f = json.loads((d / "findings.json").read_text(encoding="utf-8")) if (d / "findings.json").exists() else {}
        except ValueError:
            continue
        if info.get("ours"):
            continue
        if info.get("sha256"):
            groups.setdefault(("file", info["sha256"]), []).append(d.name)
        key = canonical(f.get("source", ""))
        if key:
            groups.setdefault(("source", key), []).append(d.name)
    return [(k[0], k[1], ids) for k, ids in groups.items() if len(ids) > 1]
