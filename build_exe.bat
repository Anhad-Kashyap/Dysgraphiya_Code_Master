@echo off
REM Batch file to build Disgraphia Detection Suite executable
REM Double-click this file to start the build process

echo.
echo =====================================================
echo Disgraphia Detection Suite - Executable Builder
echo =====================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo Python found, starting build process...
echo.

REM Run the build script
python build_executable.py

REM Keep window open
echo.
pause 