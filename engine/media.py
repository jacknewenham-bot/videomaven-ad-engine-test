"""Video players for the run's pages.

Every video the run watches is copied into RUN/research/watch/<id>/video.<ext>
by `engine watch`, so the dashboard (which serves the run folder) can play it.
These helpers find that file and render a player, falling back to the contact
sheet when the file isn't there (a watch done elsewhere, or a demo run).

    player(run_folder, watch_id, from_dir)  -> <figure> with <video> or <img>
    find(run_folder, source_url)            -> watch id whose findings/cuts name that source
    cuts(run_folder)                        -> our own finished cuts, for the gallery and checkpoint 5
"""

import json
from pathlib import Path

from . import theme

_e = theme.e
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")
CSS = """
.player{margin:0;border:1px solid var(--line);border-radius:16px;overflow:hidden;background:#000}
.player{max-width:320px}
.player video{display:block;width:100%;max-height:400px;aspect-ratio:9/16;object-fit:contain;background:#000}
.player img{display:block;width:100%;background:#fff}
.player figcaption{padding:8px 12px;font-size:13px;color:var(--muted);background:var(--paper)}
.players{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),320px))}
.vgrid{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),360px))}
"""


def _rel(from_dir: Path, target: Path) -> str:
    """Path from the page's folder to the file, for src attributes."""
    return "../" * len([x for x in from_dir.parts if x not in ("", ".")]) + Path(target).as_posix()


def file_for(run_folder, watch_id: str):
    """The watched video file (relative to the run) or None."""
    d = Path(run_folder) / "research" / "watch" / watch_id
    if not d.is_dir():
        return None
    for p in sorted(d.iterdir()):
        if p.suffix.lower() in VIDEO_EXT and p.name.startswith("video"):
            return Path("research") / "watch" / watch_id / p.name
    return None


def poster_for(run_folder, watch_id: str):
    """One frame to show before play: the second frame (past any black lead-in), else the first."""
    d = Path(run_folder) / "research" / "watch" / watch_id / "frames"
    frames = sorted(d.glob("f_*.jpg")) if d.is_dir() else []
    if not frames:
        return None
    pick = frames[1] if len(frames) > 1 else frames[0]
    return Path("research") / "watch" / watch_id / "frames" / pick.name


def sheet_for(run_folder, watch_id: str):
    p = Path(run_folder) / "research" / "watch" / watch_id / "sheet.jpg"
    return Path("research") / "watch" / watch_id / "sheet.jpg" if p.exists() else None


def player(run_folder, watch_id: str, from_dir: str = "", caption: str = "", link: str = "") -> str:
    """A <figure> that plays the watched video, or shows its contact sheet, or nothing."""
    fd = Path(from_dir)
    vid, sheet = file_for(run_folder, watch_id), sheet_for(run_folder, watch_id)
    cap = _e(caption or watch_id)
    if link and str(link).startswith(("http://", "https://")):
        cap += f" · <a href='{_e(link)}' target='_blank' rel='noopener'>original</a>"
    if vid:
        frame = poster_for(run_folder, watch_id)
        poster = f" poster='{_e(_rel(fd, frame))}'" if frame else ""
        return f"<figure class='player'><video controls preload='metadata' playsinline{poster} src='{_e(_rel(fd, vid))}'></video><figcaption>{cap}</figcaption></figure>"
    if sheet:
        return f"<figure class='player'><img src='{_e(_rel(fd, sheet))}' alt='Frames of {_e(watch_id)}, one per second' loading='lazy'><figcaption>{cap} · frames, one per second</figcaption></figure>"
    return ""


def find(run_folder, source: str):
    """The watch id whose findings or cuts name this source URL or file."""
    root = Path(run_folder) / "research" / "watch"
    if not source or not root.exists():
        return None
    s = str(source).strip().lower()
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        for name in ("findings.json", "cuts.json"):
            f = d / name
            if f.exists():
                try:
                    j = json.loads(f.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                names = [str(j.get("source", "")), str(j.get("video", ""))] + [str(x) for x in (j.get("aliases") or [])]
                for v in (x.strip().lower() for x in names):
                    # the whole link, or the same file path; never just a shared file name like video.mp4
                    if v and (v == s or v.endswith("/" + s) or s.endswith("/" + v)) and "/" in (v + s):
                        return d.name
    return None


def players_for_sources(run_folder, sources, from_dir: str = "", watch_id: str = "") -> str:
    """Players for an option: its explicit watch id first, else whatever its sources resolve to."""
    ids = []
    if watch_id:
        ids.append(watch_id)
    html = ""
    for src in sources or []:
        src = str(src)
        local = Path(run_folder) / src if src and not src.startswith(("http://", "https://")) and ".." not in src else None
        if local is not None and local.is_file() and local.suffix.lower() in VIDEO_EXT:
            html += cut_player(run_folder, Path(src), from_dir, caption=f"Ours: {Path(src).stem}")
            continue
        w = find(run_folder, src)
        if w and w not in ids:
            ids.append(w)
    links = [s for s in (sources or []) if str(s).startswith(("http://", "https://"))]
    html += "".join(player(run_folder, w, from_dir, caption=f"Source: {w}", link=links[0] if links else "") for w in ids)
    return f"<div class='players'>{html}</div>" if html else ""


def cuts(run_folder) -> list:
    """Our own finished cuts: [(relative path, label)]."""
    d = Path(run_folder) / "cuts"
    if not d.exists():
        return []
    return [(Path("cuts") / p.name, p.stem) for p in sorted(d.iterdir()) if p.suffix.lower() in VIDEO_EXT]


def cut_player(run_folder, rel: Path, from_dir: str = "", caption: str = "") -> str:
    return f"<figure class='player'><video controls preload='metadata' playsinline src='{_e(_rel(Path(from_dir), rel))}'></video><figcaption>{_e(caption or rel.stem)}</figcaption></figure>"
