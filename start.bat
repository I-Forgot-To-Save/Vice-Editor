@echo off
cd /d "%~dp0"
python -c "from PyQt6.QtCore import PYQT_VERSION_STR; import sys; sys.exit(PYQT_VERSION_STR.split('.')[:2] != ['6', '12'])" >nul 2>&1
if errorlevel 1 (
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
rem v0.66: start without a console window, and close this one straight away (no window left behind).
rem Use start_debug.bat to see error messages in a console.
where pythonw >nul 2>&1
if errorlevel 1 (
    python app.py
    exit /b
)
start "" pythonw app.py
exit /b
