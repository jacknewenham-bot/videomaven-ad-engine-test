"""First cut: turn real footage into a captioned 9:16 and 4:5 video from a cut list.

The cut list (RUN/cuts/<concept>.json) follows the approved script's timings:
{
  "concept": "C1",
  "clips": [
    {"file": "footage/take-03.mp4", "in": 1.2, "out": 4.0, "caption": "You spent $700 on a machine"},
    {"file": "footage/broll-roaster.mp4", "in": 0, "out": 3.5, "caption": "Roasted yesterday"}
  ],
  "voiceover": "footage/vo-c1.m4a",      optional: replaces the clips' own audio
  "music": "footage/music.mp3",          optional: mixed in quietly under the voice
  "caption_style": {"font": "Inter", "size": 66, "color": "#FFFFFF", "outline": "#000000"}
}

Paths are relative to the run folder. Any shape of footage works: landscape or
square shots sit over a blurred fill, so nothing gets cropped away. AI is used
for nothing here: this only cuts, captions, and exports what people filmed.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

W, H = 1080, 1920
FPS = 30


def _need_ffmpeg():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg is not installed. Install it (brew install ffmpeg), then run edit again.")


def _run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()[-600:]}")


def _has_audio(path: Path) -> bool:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return bool(r.stdout.strip())


def _duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return float(r.stdout.strip() or 0)


def _ts(t: float, sep=".") -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    if sep == ",":
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _ass_color(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def captions(clips: list, style: dict) -> tuple:
    """Return (ass_text, srt_text) with each clip's caption timed to its place in the cut."""
    font = style.get("font", "Inter")
    size = int(style.get("size", 66))
    color = _ass_color(style.get("color", "#FFFFFF"))
    outline = _ass_color(style.get("outline", "#000000"))
    ass = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Alignment, MarginL, MarginR, MarginV, BorderStyle, Outline, Shadow",
        f"Style: Cap,{font},{size},{color},{outline},&H64000000,-1,2,90,90,520,1,5,0", "",
        "[Events]", "Format: Layer, Start, End, Style, Text",
    ]
    srt, t, n = [], 0.0, 0
    for c in clips:
        length = float(c["out"]) - float(c["in"])
        text = str(c.get("caption", "")).strip()
        if text:
            n += 1
            ass.append(f"Dialogue: 0,{_ts(t)},{_ts(t + length)},Cap,{text.replace(chr(10), chr(92) + 'N')}")
            srt += [str(n), f"{_ts(t, ',')} --> {_ts(t + length, ',')}", text, ""]
        t += length
    return "\n".join(ass) + "\n", "\n".join(srt)


def _filters_available() -> set:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {line.split()[1] for line in r.stdout.splitlines() if len(line.split()) > 1 and line.strip()[0] in ".TSC"}


def _drawtext_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def drawtext_captions(clips: list, style: dict, tmp: Path) -> str:
    """Burn captions with drawtext, which every ffmpeg build has (Homebrew's lacks the subtitles filter).
    Each caption's text goes in its own file so quoting never bites."""
    size = int(style.get("size", 66))
    color = style.get("color", "#FFFFFF")
    outline = style.get("outline", "#000000")
    parts, t = [], 0.0
    for i, c in enumerate(clips):
        length = float(c["out"]) - float(c["in"])
        text = str(c.get("caption", "")).strip()
        if text:
            f = tmp / f"cap{i:03d}.txt"
            f.write_text(text, encoding="utf-8")
            parts.append(f"drawtext=textfile=cap{i:03d}.txt:fontsize={size}:fontcolor={color}:borderw=5:bordercolor={outline}"
                         f":x=(w-text_w)/2:y=h-{H - (H - 520)}-text_h:line_spacing=8:enable='between(t,{t:.3f},{t + length:.3f})'")
        t += length
    return ",".join(parts)


def validate(cut: dict, run_folder: Path) -> list:
    problems = []
    if not cut.get("clips"):
        problems.append("The cut list has no clips.")
    for i, c in enumerate(cut.get("clips", []), start=1):
        f = run_folder / c.get("file", "")
        if not f.exists():
            problems.append(f"Clip {i}: file not found: {c.get('file')}")
        try:
            if float(c["out"]) <= float(c["in"]):
                problems.append(f"Clip {i}: 'out' must be after 'in'.")
        except (KeyError, ValueError):
            problems.append(f"Clip {i}: needs numeric 'in' and 'out' seconds.")
    for key in ("voiceover", "music"):
        if cut.get(key) and not (run_folder / cut[key]).exists():
            problems.append(f"{key} file not found: {cut[key]}")
    return problems


def build(run_folder, cutlist_path) -> dict:
    _need_ffmpeg()
    folder = Path(run_folder)
    cut = json.loads(Path(cutlist_path).read_text(encoding="utf-8"))
    problems = validate(cut, folder)
    if problems:
        raise ValueError("Cut list problems:\n- " + "\n- ".join(problems))
    name = cut.get("concept", Path(cutlist_path).stem)
    out_dir = folder / "cuts"
    out_dir.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        for i, c in enumerate(cut["clips"]):
            src = folder / c["file"]
            length = float(c["out"]) - float(c["in"])
            part = tmp / f"part{i:03d}.mp4"
            vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:2[bg];"
                  f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},format=yuv420p[v]")
            cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(c["in"]), "-t", f"{length:.3f}", "-i", str(src)]
            if _has_audio(src):
                cmd += ["-filter_complex", vf, "-map", "[v]", "-map", "0:a:0"]
            else:
                cmd += ["-f", "lavfi", "-t", f"{length:.3f}", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex", vf, "-map", "[v]", "-map", "1:a"]
            cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", str(part)]
            _run(cmd)
            parts.append(part)

        listing = tmp / "parts.txt"
        listing.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
        joined = tmp / "joined.mp4"
        _run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)])

        ass, srt = captions(cut["clips"], cut.get("caption_style", {}))
        ass_path = tmp / "captions.ass"
        ass_path.write_text(ass, encoding="utf-8")
        (out_dir / f"{name}.srt").write_text(srt, encoding="utf-8")

        total = _duration(joined)
        inputs = ["-i", str(joined)]
        n = 1
        audio_src = "0:a"  # an input stream; mapped without brackets
        # Run from the temp folder and name files bare: ffmpeg's filter parser chokes on quoted
        # absolute paths on macOS, and on drive letters on Windows.
        available = _filters_available()
        if "subtitles" in available:
            filters = ["[0:v]subtitles=filename=captions.ass[v]"]
        elif "drawtext" in available:
            chain = drawtext_captions(cut["clips"], cut.get("caption_style", {}), tmp)
            filters = [f"[0:v]{chain}[v]" if chain else "[0:v]null[v]"]
        else:
            print("This ffmpeg can't burn captions (no subtitles or drawtext filter). The .srt is next to the video; add it in your editor.")
            filters = ["[0:v]null[v]"]
        if cut.get("voiceover"):
            inputs += ["-i", str((folder / cut["voiceover"]).resolve())]
            audio_src = f"{n}:a"
            n += 1
        audio = audio_src
        if cut.get("music"):
            inputs += ["-stream_loop", "-1", "-i", str((folder / cut["music"]).resolve())]
            filters.append(f"[{n}:a]volume=0.15[mus];[{audio_src}][mus]amix=inputs=2:duration=first:dropout_transition=0[aout]")
            audio = "[aout]"
            n += 1
        main = out_dir / f"{name}-9x16.mp4"
        _run(["ffmpeg", "-nostdin", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[v]", "-map", audio,
              "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(main.resolve())], cwd=str(tmp))

        feed = out_dir / f"{name}-4x5.mp4"
        _run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(main), "-vf", f"crop={W}:1350:0:(ih-1350)/2", "-c:v", "libx264",
              "-preset", "veryfast", "-crf", "20", "-c:a", "copy", "-movflags", "+faststart", str(feed)])

    return {"9x16": str(main), "4x5": str(feed), "captions": str(out_dir / f"{name}.srt"), "seconds": round(total, 2)}
