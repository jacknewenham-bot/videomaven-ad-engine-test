"""Watch a video properly: frames, cuts, and audio, so Claude reviews the video itself.

    ./wma watch VIDEO --out RUN/research/watch/<name> [--every 1]

Writes:
- frames/f_001.jpg ...    one frame every N seconds (default 1); frame k is at N*(k-1) seconds exactly
- sheet.jpg, sheet_2.jpg  contact sheets of those frames, 60 to a sheet, left to right
- shots/s_001.jpg ...     one frame from the middle of every detected shot, however short
- cuts.json               the timestamps where the shot changes, and cuts per 10 seconds
- audio.wav               the soundtrack, ready for transcription
- shots.json              one row per shot, with start and length measured from the cuts,
                          to fill in (framing, what's on screen, on-screen text, what's said).
                          This is what VideoClaw copies, shot by shot.
- watch.md                what was measured, and where the record lives (shots.json, findings.json)

Claude then reads sheet.jpg (and single frames where it needs detail), transcribes
audio.wav, and fills the shot log. Never ask the user to describe a video.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path


def _ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg isn't installed. Install it (brew install ffmpeg), or use Claude in Chrome to watch the video.")
    return exe


def duration(video) -> float:
    out = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    if not m:
        raise ValueError(f"Can't read {video}. Is it a video file?")
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def has_audio(video) -> bool:
    out = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return "Audio:" in out


def scene_scores(video) -> list:
    """(time, scene change score 0-1) for every frame."""
    p = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(video), "-vf", "select='gte(scene,0)',metadata=print:key=lavfi.scene_score",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out, t = [], None
    for line in p.stderr.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.scene_score=([\d.]+)", line)
        if m and t is not None:
            out.append((t, float(m.group(1))))
            t = None
    return out


def cuts(video, threshold: float = 0.3) -> list:
    """Timestamps (seconds) where the shot changes. A big change in the picture always counts. A smaller one
    counts when it stands well above the frames around it (two shots in similar colors), so quiet cuts aren't missed."""
    scores = scene_scores(video)
    found = []
    for i, (t, sc) in enumerate(scores):
        if t < 0.05:
            continue
        near = sorted(x for _, x in scores[max(0, i - 15): i] + scores[i + 1: i + 16])
        median = near[len(near) // 2] if near else 0.0
        local_peak = all(sc >= x for _, x in scores[max(0, i - 3): i + 4])
        if sc > threshold or (local_peak and sc > 0.02 and sc > 8 * median + 0.01):
            if not found or t - found[-1] > 0.15:
                found.append(round(t, 2))
    return found


def _ours(video: Path, out: Path) -> bool:
    """True for the run's own cuts or footage: the video sits in RUN/cuts or RUN/footage of the run it's watched into."""
    run = next((p for p in [out, *out.parents] if (p / "state.json").exists()), None)
    if run is None:
        return False
    v = video.resolve()
    return any(str(v).startswith(str((run / d).resolve()) + "/") or v.parent == (run / d).resolve() for d in ("cuts", "footage"))


def watch(video, out_dir, every: float = 1.0, source: str = "", force: bool = False) -> dict:
    from . import dedupe
    video, out = Path(video), Path(out_dir)
    if not video.exists():
        raise FileNotFoundError(f"{video} not found. Get the file first: connector, Claude in Chrome, or ask for an upload.")
    digest = dedupe.file_hash(video)
    if not force:
        earlier = dedupe.by_hash(out.parent, digest, skip=out)
        if earlier:
            raise ValueError(f"Already watched as {earlier} (same file). Use that one; add this link to its findings.json 'aliases'. --force to watch again.")
    ff = _ffmpeg()
    # Check it's a real video before making anything, so a bad file leaves no half-made folder behind
    probe = subprocess.run([ff, "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    if "Video:" not in probe or not re.search(r"Duration: \d+:\d+:[\d.]+", probe):
        raise ValueError(f"Can't read {video} as a video. Get the actual video file (mp4, mov, webm) and watch that.")
    fresh = not out.exists()
    try:
        return _watch(video, out, every, source, digest, ff)
    except BaseException:
        if fresh and out.exists():
            shutil.rmtree(out, ignore_errors=True)
        raise


def _watch(video, out, every, source, digest, ff) -> dict:
    frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    for old in frames.glob("f_*.jpg"):
        old.unlink()
    length = duration(video)
    # round=up puts frame k at exactly every*(k-1) seconds (the default rounding lands about half a second late)
    subprocess.run([ff, "-v", "error", "-y", "-i", str(video), "-vf", f"fps=1/{every}:round=up,scale=360:-2", "-q:v", "4",
                    str(frames / "f_%03d.jpg")], check=True)
    shots = sorted(frames.glob("f_*.jpg"))
    cols, per_sheet = 6, 60  # 10 rows a sheet keeps each image well under JPEG's 65,535-pixel height limit
    for old in out.glob("sheet*.jpg"):
        old.unlink()
    sheets = []
    for page, first in enumerate(range(0, max(1, len(shots)), per_sheet)):
        n = min(per_sheet, len(shots) - first) or 1
        name = "sheet.jpg" if page == 0 else f"sheet_{page + 1}.jpg"
        subprocess.run([ff, "-v", "error", "-y", "-start_number", str(first + 1), "-i", str(frames / "f_%03d.jpg"),
                        "-vf", f"tile={cols}x{max(1, -(-n // cols))}:padding=6:margin=6:color=white", "-frames:v", "1", "-q:v", "4",
                        str(out / name)], check=True)
        sheets.append(name)
    cut_times = cuts(video)
    audio = None
    if has_audio(video):
        audio = out / "audio.wav"
        subprocess.run([ff, "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(audio)], check=True)
    ours = _ours(video, out)  # our own cut or footage, not a reference
    kept = out / ("video" + (video.suffix.lower() or ".mp4"))
    if video.resolve() != kept.resolve():
        shutil.copyfile(video, kept)  # keep the file with its findings, so the dashboard can play it
    info = {
        "video": str(video), "file": kept.name, "ours": ours, "sha256": digest, "source": source, "seconds": round(length, 2), "frame_every_s": every, "frames": len(shots),
        "sheet": str(out / "sheet.jpg"), "sheets": sheets,
        "sheet_layout": f"{cols} across, read left to right, top to bottom; frame k is at {every}*(k-1) seconds" + (f"; {per_sheet} frames a sheet" if len(sheets) > 1 else ""),
        "cuts_at_s": cut_times, "cuts_per_10s": round(10 * len(cut_times) / length, 1) if length else 0,
        "audio": str(audio) if audio else None,
    }
    (out / "cuts.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    bounds = [0.0] + [t for t in cut_times if 0 < t < length] + [round(length, 2)]
    shots = [{"shot": i + 1, "at": round(a, 2), "len": round(b - a, 2), "framing": "", "screen": "", "text": "", "said": ""}
             for i, (a, b) in enumerate(zip(bounds, bounds[1:])) if b - a > 0.05]
    # One frame from the middle of every shot, so even a 0.3-second shot is seen
    sdir = out / "shots"
    sdir.mkdir(exist_ok=True)
    for old in sdir.glob("s_*.jpg"):
        old.unlink()
    for i, sh in enumerate(shots, 1):
        img = sdir / f"s_{i:03d}.jpg"
        subprocess.run([ff, "-v", "error", "-y", "-ss", f"{sh['at'] + sh['len'] / 2:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=360:-2", "-q:v", "4", str(img)], check=False)
        if img.exists():
            sh["frame"] = f"shots/{img.name}"
    (out / "shots.json").write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")
    info["shots"] = len(shots)
    sheet_list = ", ".join(f"`{x}`" for x in sheets)
    (out / "watch.md").write_text(f"""# Watched: {video.name}

{round(length, 1)} seconds, {len(cut_times)} cuts ({info['cuts_per_10s']} per 10 seconds), {len(shots)} shots, {'has audio' if audio else 'no audio'}.

This file is written by `./wma watch` and only lists what was measured. The record of the video is in two files next to it:

- `shots.json`: one row per shot with its start, length, and a middle frame (`shots/`). Fill framing, what's on screen, on-screen text, and what's said. If this video becomes the one to copy, the brief follows these rows.
- `findings.json`: hook type, why it works, beats with times, strongest and weakest beat, what to copy, and buyer words heard. `./wma findings RUN` gathers them.

Frames: {sheet_list}, one frame every {every:g} seconds; frame k is at {every:g} x (k - 1) seconds.{' Audio: `audio.wav`, for the transcript.' if audio else ''}
""", encoding="utf-8")
    fj = out / "findings.json"
    if not fj.exists() and not ours:
        fj.write_text(json.dumps({
            "video": video.name, "source": source, "aliases": [], "kind": "", "picked_because": "", "hook_type": "", "hook_why": "",
            "beats": [{"beat": "hook", "at": 0, "len": 0, "note": ""}], "strongest_beat": "", "weakest_beat": "",
            "copy": [], "dont_copy": [], "buyer_words": [], "scores": {"hold_3s": None, "outlier_x": None, "spend_days": None},
        }, indent=2) + "\n", encoding="utf-8")
    return info
