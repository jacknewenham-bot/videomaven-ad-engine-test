"""A local web app for a run: open it in the browser, click decisions, watch it update.

    python -m engine serve RUN            (opens http://127.0.0.1:8765/)

Serves the run folder on localhost only. The pages the engine already writes become live:
- every page refreshes itself when the run changes (Claude finishes a stage, you decide)
- a decision page's "Approve" records the decision straight into the run, no copy and paste
- the journey map is the home page

Claude keeps working from the chat (Claude Code), where your account's credits are used.
This page is the dashboard. Nothing here calls a model.
"""

import json
import mimetypes
import os
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import comments, handoff, journey, review_page, style, visual
from .run import Run

LIVE = """
<script>
window.__ENGINE_API=true;
(function(){let v=null;async function tick(){try{const r=await fetch('/api/version',{cache:'no-store'});const j=await r.json();
  if(v===null)v=j.version;else if(j.version!==v){if(window.__cmBusy&&window.__cmBusy()){}else location.reload();}}catch(e){}setTimeout(tick,2500);}tick();})();
</script>
"""


def _version(folder: Path) -> str:
    latest = 0.0
    for p in [folder / "state.json", folder / "journey.html", folder / "handoff.html", *(folder / "reviews").glob("*.html"), *(folder / "visuals").glob("*.html")]:
        if p.exists():
            latest = max(latest, p.stat().st_mtime)
    return str(latest)


def make_handler(folder: Path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, target: Path, ctype: str):
            """Stream a file with Range support, so videos play and seek in every browser."""
            size = target.stat().st_size
            start, end = 0, size - 1
            rng = self.headers.get("Range", "")
            partial = False
            if rng.startswith("bytes="):
                a, _, b = rng[6:].partition("-")
                try:
                    if a:
                        start = int(a)
                        end = int(b) if b else size - 1
                    elif b:
                        start = max(0, size - int(b))
                    partial = True
                except ValueError:
                    start, end, partial = 0, size - 1, False
                if start >= size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                end = min(end, size - 1)
            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with target.open("rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        return
                    left -= len(chunk)

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            if path == "/api/version":
                return self._send(200, json.dumps({"version": _version(folder), "run": str(folder.resolve())}).encode(), "application/json")
            if path == "/api/state":
                run = Run(folder)
                data = {"brand": run._load().get("brand"), "next": (run.next_stage().id if run.next_stage() else None),
                        "stages": {s.id: st for s, st in run.status()}}
                return self._send(200, json.dumps(data).encode(), "application/json")
            if path == "/api/comments":
                return self._send(200, json.dumps({"comments": comments.all_comments(folder)}).encode(), "application/json")
            if path in ("/", ""):
                path = "/journey.html"
            target = (folder / path.lstrip("/")).resolve()
            if folder.resolve() not in target.parents and target != folder.resolve():
                return self._send(403, b"Outside the run folder.", "text/plain")
            if target.is_dir():
                listing = "".join(f"<li><a href='{p.name}{'/' if p.is_dir() else ''}'>{p.name}</a></li>" for p in sorted(target.iterdir()))
                return self._send(200, f"<!DOCTYPE html><meta charset=utf-8><title>{target.name}</title><ul>{listing}</ul>".encode())
            if not target.exists():
                return self._send(404, b"Not here yet. Claude hasn't written this file.", "text/plain")
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            if target.suffix.lower() in (".mp4", ".mov", ".webm", ".m4v", ".wav", ".mp3"):
                return self._send_file(target, ctype)
            body = target.read_bytes()
            if target.suffix == ".html":
                body = body.replace(b"</head>", LIVE.encode() + b"</head>", 1)
                if b"</body>" in body:
                    i = body.rfind(b"</body>")
                    body = body[:i] + comments.UI.encode() + body[i:]
                else:
                    body += comments.UI.encode()
                ctype = "text/html; charset=utf-8"
            elif target.suffix == ".md":
                ctype = "text/plain; charset=utf-8"
            return self._send(200, body, ctype)

        def do_POST(self):
            path = urlparse(self.path).path
            origin = self.headers.get("Origin", "")
            if origin and urlparse(origin).netloc != self.headers.get("Host", ""):
                return self._send(403, json.dumps({"error": "Only this dashboard can post here."}).encode(), "application/json")
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                d = json.loads(raw or b"{}")
            except ValueError:
                return self._send(400, json.dumps({"error": "Bad JSON"}).encode(), "application/json")
            if path == "/api/comment":
                try:
                    c = comments.add(folder, d.get("page", ""), d.get("text", ""), d.get("anchor", ""), d.get("label", ""), d.get("author", ""))
                    return self._send(200, json.dumps({"ok": True, "comment": c}).encode(), "application/json")
                except ValueError as ex:
                    return self._send(400, json.dumps({"error": str(ex)}).encode(), "application/json")
            if path != "/api/decide":
                return self._send(404, json.dumps({"error": "No such action"}).encode(), "application/json")
            cp, approve = d.get("checkpoint", ""), bool(d.get("approve"))
            picks, reviewer, notes = list(d.get("picks") or []), d.get("reviewer") or "unnamed", d.get("notes") or ""
            try:
                board = folder / "proposals" / "cp3b.json"
                if cp == "cp3b" and approve and board.exists():
                    style.resolve(json.loads(board.read_text(encoding="utf-8")), picks)
                Run(folder).review(cp, reviewer, approve, notes, picks)
                if cp == "cp3b" and approve and board.exists():
                    style.build(folder)
                (folder / "decisions").mkdir(exist_ok=True)
                (folder / "decisions" / f"{cp}.json").write_text(json.dumps(
                    {"checkpoint": cp, "reviewer": reviewer, "approve": approve, "picks": picks, "notes": notes}, indent=2) + "\n", encoding="utf-8")
                visual.build(folder, cp)
                if (folder / "proposals" / f"{cp}.json").exists():
                    from . import review_page
                    review_page.build(folder, cp)
                if cp == "cp4" and approve:
                    handoff.build(folder)
                journey.build(folder)
                nxt = Run(folder).next_stage()
                return self._send(200, json.dumps({"ok": True, "next": nxt.name if nxt else None,
                                                   "next_you": (nxt.you_do if nxt else "")}).encode(), "application/json")
            except Exception as ex:  # the page shows the reason
                return self._send(400, json.dumps({"error": str(ex)}).encode(), "application/json")

    return Handler


def make_server(run_folder, port: int = 0):
    """A server bound to 127.0.0.1 (port 0 picks a free one). Used by tests and by serve()."""
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(Path(run_folder)))


def serve(run_folder, port: int = 8765, open_browser: bool = True):
    folder = Path(run_folder).resolve()
    if not (folder / "state.json").exists():
        raise FileNotFoundError(f"{folder} isn't a run. Start one: python -m engine init {folder} --brand ...")
    if not (folder / "journey.html").exists():
        journey.build(folder)
    server = None
    for candidate in range(port, port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), make_handler(folder))
            break
        except OSError:
            continue
    if server is None:
        raise OSError(f"Ports {port} to {port + 19} are all busy. Try --port 9000.")
    if candidate != port:
        print(f"Port {port} was busy, using {candidate}.")
    port = candidate
    url = f"http://127.0.0.1:{port}/"
    from . import dashboard
    dashboard.record(folder, port)
    print(f"Run dashboard: {url}  (Ctrl+C to stop)")
    print("Keep Claude Code open in the same folder. This page updates as it works; your clicks are recorded into the run.")
    if open_browser and not os.environ.get("ENGINE_NO_BROWSER"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
