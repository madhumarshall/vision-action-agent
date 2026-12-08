#!/usr/bin/env python3
"""One-command browser launcher for the Vision Action Agent."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    if "--help" in sys.argv and len(sys.argv) == 2:
        print(
            "Vision Action Agent browser launcher\n\n"
            "Creates a local virtual environment on first run, installs dependencies, "
            "and opens the local one-frame camera UI.\n"
            "Usage:\n"
            "  ./runManuallyUi.py\n"
            "  ./runManuallyUi.py --no-browser\n"
            "  ./runManuallyUi.py --port 8770\n"
        )
        return 0
    return subprocess.call(
        [sys.executable, str(ROOT / "runManually.py"), "web", *sys.argv[1:]],
        cwd=ROOT,
    )


if __name__ == "__main__":
    raise SystemExit(main())
