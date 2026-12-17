# -*- coding: utf-8 -*-
"""Lanzador silencioso del Mini-ERP de Costos Pro (5 Módulos)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

BASE_DIR = Path(__file__).resolve().parent
MAIN_SCRIPT = BASE_DIR / "main.py"
SHARED_VENV = Path(r"C:\Users\mlope\.gemini\antigravity\scratch\calculadora_costos_pro\.venv\Scripts")


def main() -> None:
    for cand in (
        BASE_DIR / ".venv" / "Scripts" / "pythonw.exe",
        BASE_DIR / ".venv" / "Scripts" / "python.exe",
        SHARED_VENV / "pythonw.exe",
        SHARED_VENV / "python.exe",
    ):
        if cand.is_file():
            exe = str(cand)
            break
    else:
        exe = sys.executable

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    subprocess.Popen([exe, str(MAIN_SCRIPT)], cwd=str(BASE_DIR), creationflags=flags)


if __name__ == "__main__":
    main()
