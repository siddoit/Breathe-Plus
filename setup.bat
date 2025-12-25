@echo off
title Breath+ Setup
color 0b

echo ==============================================
echo       INSTALLING BREATH+ REQUIREMENTS
echo ==============================================
echo.

:: 1. Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    color 0c
    echo [ERROR] Python is not installed.
    echo Please install Python from python.org and ensure "Add to PATH" is ticked.
    pause
    exit
)

:: 2. Install Libraries
echo Installing required libraries...
echo.
pip install streamlit pandas paho-mqtt requests

echo.
echo ==============================================
echo          INSTALLATION COMPLETE
echo ==============================================
echo.
pause