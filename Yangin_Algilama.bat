@echo off
cd /d "%~dp0"

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" gui.py
) else (
    echo .venv bulunamadi. Once kurulumu yapin:
    echo   py -m venv .venv
    echo   .venv\Scripts\activate
    echo   python -m pip install -r requirements.txt
    pause
)
