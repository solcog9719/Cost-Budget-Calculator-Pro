"""Desktop launcher compatible with Menu Maestro Pro."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

BASE_DIR = Path(__file__).resolve().parent
VENV_PYTHONW = BASE_DIR / ".venv" / "Scripts" / "pythonw.exe"
VENV_PYTHON = BASE_DIR / ".venv" / "Scripts" / "python.exe"
DESKTOP_SCRIPT = BASE_DIR / "desktop_app.py"


def main() -> None:
    if VENV_PYTHONW.is_file():
        exe = str(VENV_PYTHONW)
    elif VENV_PYTHON.is_file():
        exe = str(VENV_PYTHON)
    else:
        exe = sys.executable

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    subprocess.Popen([exe, str(DESKTOP_SCRIPT)], cwd=str(BASE_DIR), creationflags=creationflags)


if __name__ == "__main__":
    main()
