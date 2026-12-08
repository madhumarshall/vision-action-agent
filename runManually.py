#!/usr/bin/env python3
"""Bootstrap a local environment and forward to the vision agent CLI."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def main() -> int:
    if "--help" in sys.argv and len(sys.argv) == 2:
        print(
            "Vision Action Agent launcher\n\n"
            "Commands are forwarded to: python -m vision_agent\n"
            "Examples:\n"
            "  ./runManually.py web\n"
            "  ./runManually.py analyze \"describe objects\" --image approved.jpg\n"
            "  ./runManually.py preload\n"
        )
        return 0
    interpreter = venv_python()
    if not interpreter.exists():
        print("Creating the local .venv for the Vision Action Agent...")
        created = subprocess.run(
            [sys.executable, "-m", "venv", str(VENV)],
            cwd=ROOT,
            check=False,
        )
        if created.returncode != 0:
            return created.returncode
    marker = VENV / ".vision-agent-installed"
    if not marker.exists():
        print("Installing Vision Action Agent and local vision dependencies...")
        installed = subprocess.run(
            [str(interpreter), "-m", "pip", "install", "-e", str(ROOT)],
            cwd=ROOT,
            check=False,
        )
        if installed.returncode != 0:
            return installed.returncode
        marker.write_text("installed\n", encoding="utf-8")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = (
        str(ROOT / "src")
        + (os.pathsep + environment["PYTHONPATH"] if environment.get("PYTHONPATH") else "")
    )
    command = [str(interpreter), "-m", "vision_agent", *sys.argv[1:]]
    return subprocess.call(command, cwd=ROOT, env=environment)


if __name__ == "__main__":
    raise SystemExit(main())
