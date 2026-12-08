@echo off
echo Starting Disgraphia Detection Suite...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    echo.
    pause
    exit /b 1
)

REM Check if required dashboard packages are installed
python -c "import webview" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    python -m pip install -r requirements.txt
)

REM Launch the modern React dashboard
echo Launching modern dashboard...
python main_app.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo Application ended with an error.
    pause
)
