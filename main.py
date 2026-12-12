"""Run the converter from a checkout with plain Python or a local virtualenv."""

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    # Preserve the caller's directory when launched by a wrapper elsewhere on PATH.
    root = Path(__file__).resolve().parent
    python = (
        root
        / ".venv"
        / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    )
    if python.is_file() and Path(sys.prefix) != root / ".venv":
        raise SystemExit(subprocess.call([str(python), __file__, *sys.argv[1:]]))

    from src.cli import main

    raise SystemExit(main())
