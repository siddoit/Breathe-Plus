@echo off
title Breath+ Dashboard Controller
color 0a

echo ==============================================
echo          STARTING BREATH+ SYSTEM
echo ==============================================
echo.

:: 1. Force navigation to the folder where this script lives
cd /d "%~dp0"

:: 2. Check if src exists relative to script
if exist "src\" (
    echo [OK] Found src folder. Moving into it...
    cd src
) else (
    color 0c
    echo [ERROR] Could not find the 'src' folder!
    echo Current location: %CD%
    echo.
    echo Make sure folder structure is:
    echo   [Folder]
    echo    |-- START_APP.bat
    echo    |-- src/
    echo         |-- app.py
    echo         |-- bridge.py
    pause
    exit
)

:: 3. Check Mosquitto (Just a warning)
tasklist /FI "IMAGENAME eq mosquitto.exe" 2>NUL | find /I /N "mosquitto.exe">NUL
if "%ERRORLEVEL%"=="1" (
    echo [WARNING] Mosquitto Broker isn't running.
    echo Make sure MQTT Service is ON.
    echo.
)

:: 4. Start Bridge (Hidden/Minimized)
echo [1/2] Starting Data Bridge...
start "Breath+ Bridge" /min python bridge.py

timeout /t 2 /nobreak >nul

:: 5. Start Web App
echo [2/2] Launching Dashboard...
echo.
echo ----------------------------------------------------
echo   App is running!
echo   Close this window to stop the system.
echo ----------------------------------------------------
echo.

:: Use 'python -m streamlit' which is more reliable than just 'streamlit'
python -m streamlit run app.py

:: 6. If Streamlit crashes, DO NOT CLOSE. Let user see error.
echo.
echo ====================================================
echo    CRASH DETECTED or APP CLOSED
echo ====================================================
echo.
taskkill /fi "WINDOWTITLE eq Breath+ Bridge" >nul 2>&1
pause