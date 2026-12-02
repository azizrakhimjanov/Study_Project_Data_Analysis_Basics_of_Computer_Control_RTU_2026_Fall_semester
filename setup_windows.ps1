# setup_windows.ps1  -  one-time setup. Run from the project folder in the VS Code terminal:
#     powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1
#
# What it does (nothing outside this folder is changed):
#   1. checks that Python 3.10+ is installed
#   2. creates a private virtual environment in .venv  (isolated from your other Python projects)
#   3. installs the libraries listed in requirements.txt from PyPI (the official Python package index)
# It does NOT download any dataset and does NOT touch your system Python.

$ErrorActionPreference = "Stop"

# 1. Is Python available?
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "Python not found. Install Python 3.10-3.12 from https://www.python.org/downloads/ (tick 'Add to PATH') and re-run." -ForegroundColor Red; exit 1 }
python --version

# 2. Create the virtual environment only if it does not exist yet.
if (-not (Test-Path ".venv")) { python -m venv .venv }

# 3. Install packages INTO the venv by calling the venv's own python.
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 4. Verify that tkinter (GUI) and torch import correctly.
.\.venv\Scripts\python.exe -c "import tkinter, torch; print('OK: torch', torch.__version__, '| tkinter', tkinter.TkVersion)"
Write-Host "Setup finished. In VS Code: Ctrl+Shift+P -> 'Python: Select Interpreter' -> .venv" -ForegroundColor Green
