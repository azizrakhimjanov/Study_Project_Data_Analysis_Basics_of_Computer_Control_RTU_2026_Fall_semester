#!/usr/bin/env bash
# setup_mac_linux.sh - same as setup_windows.ps1 for macOS / Linux.   Run:  bash setup_mac_linux.sh
set -e                                   # stop at the first error
python3 --version                        # 1. Python must exist (3.10+)
[ -d .venv ] || python3 -m venv .venv    # 2. private virtual environment
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt   # 3. libraries from PyPI only
# 4. verify. If tkinter fails on Linux: sudo apt install python3-tk
.venv/bin/python -c "import tkinter, torch; print('OK: torch', torch.__version__, '| tkinter', tkinter.TkVersion)"
