@echo off
title Disgraphia Detection Suite
echo ========================================
echo   Disgraphia Detection Suite
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Change to parent directory (where main_app.py is located)
cd /d "%~dp0.."

REM Check if main_app.py exists
if not exist "main_app.py" (
    echo Error: main_app.py not found
    echo Please ensure you're running this from the correct directory
    pause
    exit /b 1
)

REM Install the web dashboard dependency when needed
python -c "import webview" >nul 2>&1
if errorlevel 1 (
    echo Installing dashboard dependencies...
    python -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)

REM Run the modern React dashboard
echo Starting modern Disgraphia dashboard...
echo.
python main_app.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo Application exited with an error
    pause
) 
