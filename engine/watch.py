"""Watch a video properly: frames, cuts, and audio, so Claude reviews the video itself.

    python -m engine watch VIDEO --out RUN/research/watch/<name> [--every 1]

Writes:
- frames/f_001.jpg ...    one frame every N seconds (default 1)
- sheet.jpg               a contact sheet of those frames, in order, left to right
- cuts.json               the timestamps where the shot changes, and cuts per 10 seconds
- audio.wav               the soundtrack, ready for transcription
- shots.json              one row per shot, with start and length measured from the cuts,
                          to fill in (framing, what's on screen, on-screen text, what's said).
                          This is what VideoClaw copies, shot by shot.
- watch.md                a shot log to fill in from the frames and transcript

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


def cuts(video, threshold: float = 0.3) -> list:
    """Timestamps (seconds) where the picture changes enough to count as a cut."""
    p = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(video), "-vf", f"select='gt(scene,{threshold})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", p.stderr)]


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
    frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    for old in frames.glob("f_*.jpg"):
        old.unlink()
    length = duration(video)
    subprocess.run([ff, "-v", "error", "-y", "-i", str(video), "-vf", f"fps=1/{every},scale=360:-2", "-q:v", "4",
                    str(frames / "f_%03d.jpg")], check=True)
    shots = sorted(frames.glob("f_*.jpg"))
    cols = 6
    rows = max(1, -(-len(shots) // cols))
    subprocess.run([ff, "-v", "error", "-y", "-start_number", "1", "-i", str(frames / "f_%03d.jpg"),
                    "-vf", f"tile={cols}x{rows}:padding=6:margin=6:color=white", "-frames:v", "1", "-q:v", "4",
                    str(out / "sheet.jpg")], check=True)
    cut_times = cuts(video)
    audio = None
    if has_audio(video):
        audio = out / "audio.wav"
        subprocess.run([ff, "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(audio)], check=True)
    ours = any(part in ("cuts", "footage") for part in video.resolve().parts)  # our own video, not a reference
    kept = out / ("video" + (video.suffix.lower() or ".mp4"))
    if video.resolve() != kept.resolve():
        shutil.copyfile(video, kept)  # keep the file with its findings, so the dashboard can play it
    info = {
        "video": str(video), "file": kept.name, "ours": ours, "sha256": digest, "source": source, "seconds": round(length, 2), "frame_every_s": every, "frames": len(shots),
        "sheet": str(out / "sheet.jpg"), "sheet_layout": f"{cols} across, read left to right, top to bottom; frame k is at {every}*(k-1) seconds",
        "cuts_at_s": cut_times, "cuts_per_10s": round(10 * len(cut_times) / length, 1) if length else 0,
        "audio": str(audio) if audio else None,
    }
    (out / "cuts.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    bounds = [0.0] + [t for t in cut_times if 0 < t < length] + [round(length, 2)]
    shots = [{"shot": i + 1, "at": round(a, 2), "len": round(b - a, 2), "framing": "", "screen": "", "text": "", "said": ""}
             for i, (a, b) in enumerate(zip(bounds, bounds[1:])) if b - a > 0.05]
    (out / "shots.json").write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")
    info["shots"] = len(shots)
    rows_md = "\n".join(f"| {round(every * i, 1)}s | | | |" for i in range(len(shots)))
    (out / "watch.md").write_text(f"""# Watched: {video.name}

{round(length, 1)} seconds · {len(cut_times)} cuts ({info['cuts_per_10s']} per 10 seconds) · {'has audio' if audio else 'no audio'}

Filled from the frames in `sheet.jpg` and the transcript of `audio.wav`, not from anyone's description.

## Transcript

(paste the transcript of audio.wav here, with timestamps)

## Shots

Fill `shots.json` (one row per shot, start and length already measured): framing, what's on screen, on-screen text, and what's said. If this video becomes the primary style, VideoClaw copies these shots one for one.

## Second by second

| Time | What's on screen | On-screen text | What's said |
| --- | --- | --- | --- |
{rows_md}

## Labels

- Hook (first 3 seconds):
- Format:
- Messenger:
- Awareness:
- Desire:
- Pacing: {info['cuts_per_10s']} cuts per 10 seconds
- Captions:
- Proof shown:
- Call to action:
- Sound:

## Findings

Fill every line. This is what the run learns from this video. `python -m engine findings RUN` gathers these across all watched videos.

- Where it came from (kind): own ad, competitor ad, outlier, reference, organic
- Why it was picked: (the evidence: outlier multiple, hold rate, spend, purchases, comments)
- Hook type: (question, callout, number, mistake, object to lens, price shock, demo, before-after)
- Why the hook works: (one line, mechanism not adjectives)
- Beats, in order with times: (hook 0-2s, problem 2-6s, proof 6-10s, offer 10-15s)
- Strongest beat and why:
- Weakest beat and why:
- What to copy: (the structure, the shot, the device; never the words)
- What not to copy:
- Buyer words heard: ("..." with the time)

### Also fill `findings.json` next to this file. Same content, as data.
""", encoding="utf-8")
    fj = out / "findings.json"
    if not fj.exists() and not ours:
        fj.write_text(json.dumps({
            "video": video.name, "source": source, "aliases": [], "kind": "", "picked_because": "", "hook_type": "", "hook_why": "",
            "beats": [{"beat": "hook", "at": 0, "len": 0, "note": ""}], "strongest_beat": "", "weakest_beat": "",
            "copy": [], "dont_copy": [], "buyer_words": [], "scores": {"hold_3s": None, "outlier_x": None, "spend_days": None},
        }, indent=2) + "\n", encoding="utf-8")
    return info
