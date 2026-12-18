"""Keep the run's dashboard up without anyone remembering to start it.

    ensure(run_folder, page=None, open_page=False) -> url or None

Checks RUN/.dashboard.json for a live server (it answers /api/version). If none,
starts `python -m engine serve RUN --no-open` as its own detached process, so it
outlives the command that started it, waits until it answers, and records the
port. With open_page, opens the browser at that page (the journey map by default).

init opens the journey map, review opens the decision page, export opens the
hand-off page, and next/done print the link, so the person can always see what is
going on and click their decisions.

Set ENGINE_NO_DASHBOARD=1 to turn it off (tests, CI, the demo script) and
ENGINE_NO_BROWSER=1 to start the server without opening a browser.
"""

import json
import os
import platform
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

INFO = ".dashboard.json"
ROOT = Path(__file__).resolve().parent.parent


def _alive(port: int, folder=None) -> bool:
    """True when a dashboard answers on the port, and (given a folder) it serves that run, not another one."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/version", timeout=1.5) as r:
            if r.status != 200:
                return False
            if folder is None:
                return True
            run = json.loads(r.read().decode("utf-8")).get("run")
            return not run or Path(run).resolve() == Path(folder).resolve()
    except Exception:
        return False


def _port_free(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _last_port(folder: Path) -> int:
    try:
        return int(json.loads((folder / INFO).read_text(encoding="utf-8")).get("port", 0))
    except (ValueError, OSError):
        return 0


def remote_session() -> bool:
    """True when this runs somewhere the person's browser can't reach (a cloud container)."""
    if os.environ.get("CLAUDE_CODE_REMOTE") or os.environ.get("CODESPACES"):
        return True
    if platform.system() == "Linux" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") or os.environ.get("BROWSER")):
        return True
    return False


def running(run_folder):
    """The live dashboard's url, or None."""
    port = _last_port(Path(run_folder))
    return f"http://127.0.0.1:{port}/" if port and _alive(port, run_folder) else None


def record(run_folder, port: int) -> None:
    try:
        (Path(run_folder) / INFO).write_text(json.dumps({"port": port, "pid": os.getpid(), "at": time.time()}), encoding="utf-8")
    except OSError:
        pass


def start(run_folder):
    """Start a detached server for the run and wait for it to answer. Returns the url or None."""
    folder = Path(run_folder).resolve()
    log = open(folder / ".dashboard.log", "ab")
    kwargs = {"cwd": str(ROOT), "stdout": log, "stderr": log, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True  # survives the shell that started it
    env = dict(os.environ, ENGINE_NO_BROWSER="1", PYTHONIOENCODING="utf-8")
    # Reuse the run's last port when it's free, so a tab left open from before keeps working.
    last = _last_port(folder)
    port = last if last and _port_free(last) else 8765
    subprocess.Popen([sys.executable, "-m", "engine", "serve", str(folder), "--no-open", "--port", str(port)], env=env, **kwargs)
    for _ in range(50):
        time.sleep(0.1)
        url = running(folder)
        if url:
            return url
    return None


def ensure(run_folder, page: str = "", open_page: bool = False, say: bool = True):
    """Make sure the dashboard is up; open the page if asked. Prints one line either way."""
    if os.environ.get("ENGINE_NO_DASHBOARD"):
        return None
    folder = Path(run_folder)
    if not (folder / "state.json").exists():
        return None
    url = running(folder)
    restarted = False
    if not url:
        url = start(folder)
        restarted = bool(url)
    if not url:
        print(f"Your WMA page didn't start. Start it by hand: python -m engine serve {folder}")
        return None
    full = url + page.lstrip("/")
    if remote_session():
        if say:
            print(f"Your WMA page: {full}")
        print("This session runs in the cloud, so the page can't open on your computer. "
              "Run WMA in Claude Code on your own machine to see it.")
        return full
    # Open the browser when asked, and also whenever the page had to be restarted (the old tab may be gone).
    if (open_page or restarted) and not os.environ.get("ENGINE_NO_BROWSER"):
        try:
            ok = webbrowser.open(full)
        except Exception:
            ok = False
        if ok:
            print(f"Opened in your browser: {full}")
            print(f"If you don't see it, click the link or run: python -m engine open {folder}")
        else:
            print(f"Couldn't open a browser by itself. Open this link: {full}")
    elif say:
        print(f"Your WMA page: {full}")
    return full
