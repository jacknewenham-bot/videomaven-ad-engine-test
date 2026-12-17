import sys

# Windows consoles still default to a legacy code page. The pages and the next-step block use
# arrows and check marks, so make stdout and stderr UTF-8 before anything prints.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

from .cli import main  # noqa: E402

sys.exit(main())
