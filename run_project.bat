@echo off
setlocal EnableDelayedExpansion
title IoT Cyberattack Detection - Project Launcher

rem Always run from the project root directory (safe with spaces/parentheses)
cd /d "%~dp0"
set "PROJECT_DIR=%CD%"

echo ============================================================
echo   IoT Cyberattack Detection System - Launcher
echo ============================================================
echo.

rem -- 1. Ensure .env and logs folder exist --------------------
if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [OK] Created .env from .env.example
    )
)
if not exist "logs" mkdir "logs"

rem -- 2. Locate Python and verify dependencies -----------------
set "PYTHON_CMD="
if exist "venv\Scripts\python.exe" set "PYTHON_CMD="!PROJECT_DIR!\venv\Scripts\python.exe""
if not defined PYTHON_CMD (
    where python >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
    where py >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)
if not defined PYTHON_CMD (
    echo [ERROR] Python was not found. Please install Python 3.10 or newer and try again.
    pause
    exit /b 1
)

!PYTHON_CMD! -c "import paho.mqtt.client, dotenv, colorlog" >nul 2>&1
if not errorlevel 1 goto deps_ready

if exist "venv\lib\python3.14\site-packages\paho" (
    if defined PYTHONPATH (
        set "PYTHONPATH=!PROJECT_DIR!\venv\lib\python3.14\site-packages;!PYTHONPATH!"
    ) else (
        set "PYTHONPATH=!PROJECT_DIR!\venv\lib\python3.14\site-packages"
    )
    !PYTHON_CMD! -c "import paho.mqtt.client, dotenv, colorlog" >nul 2>&1
    if not errorlevel 1 goto deps_ready
)

echo [INFO] Installing Python dependencies from requirements.txt...
!PYTHON_CMD! -m pip install -r requirements.txt
!PYTHON_CMD! -c "import paho.mqtt.client, dotenv, colorlog" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Required Python packages could not be imported.
    pause
    exit /b 1
)

:deps_ready
echo [OK] Python environment ready (!PYTHON_CMD!).

rem -- 3. Start Mosquitto Broker (port 1883) if not running -----
netstat -ano 2>nul | findstr /R ":1883 .*LISTENING" >nul
if not errorlevel 1 (
    echo [OK] Mosquitto broker is already running on port 1883.
    goto broker_ready
)

set "MOSQUITTO_EXE="
for /f "delims=" %%I in ('where mosquitto 2^>nul') do if not defined MOSQUITTO_EXE set "MOSQUITTO_EXE=%%I"
if not defined MOSQUITTO_EXE if exist "C:\Program Files\mosquitto\mosquitto.exe" set "MOSQUITTO_EXE=C:\Program Files\mosquitto\mosquitto.exe"
if not defined MOSQUITTO_EXE if exist "C:\Program Files (x86)\mosquitto\mosquitto.exe" set "MOSQUITTO_EXE=C:\Program Files (x86)\mosquitto\mosquitto.exe"

if not defined MOSQUITTO_EXE (
    echo.
    echo [WARNING] Mosquitto MQTT broker was not found on this PC.
    echo           Download from: https://mosquitto.org/download/
    echo           The Detection Engine requires a broker on localhost:1883.
    echo.
    choice /C YN /M "Continue anyway (Y) or Exit to install Mosquitto (N)?"
    if errorlevel 2 exit /b 1
    goto start_nodered
)

for %%F in ("!MOSQUITTO_EXE!") do set "MOSQUITTO_DIR=%%~dpF"
if not exist "broker\passwd" (
    if exist "!MOSQUITTO_DIR!mosquitto_passwd.exe" (
        echo [INFO] Creating broker\passwd for project MQTT users...
        "!MOSQUITTO_DIR!mosquitto_passwd.exe" -c -b "broker\passwd" pico_sensor pico_pass_2024
        "!MOSQUITTO_DIR!mosquitto_passwd.exe" -b "broker\passwd" detection_engine engine_pass_2024
        "!MOSQUITTO_DIR!mosquitto_passwd.exe" -b "broker\passwd" nodered_dashboard dashboard_pass_2024
        "!MOSQUITTO_DIR!mosquitto_passwd.exe" -b "broker\passwd" attacker_sim attacker_pass_2024
    )
)

echo [INFO] Starting Mosquitto broker on port 1883...
if exist "broker\passwd" (
    start "Mosquitto MQTT Broker" cmd /k ""!MOSQUITTO_EXE!" -v -c broker\mosquitto.windows.conf"
) else (
    start "Mosquitto MQTT Broker" cmd /k ""!MOSQUITTO_EXE!" -v -p 1883"
)
timeout /t 2 /nobreak >nul

:broker_ready

rem -- 4. Start Node-RED Dashboard (port 1880) if not running ---
:start_nodered
netstat -ano 2>nul | findstr /R ":1880 .*LISTENING" >nul
if not errorlevel 1 (
    echo [OK] Node-RED is already running on port 1880.
    goto start_engine
)

set "NODERED_EXE="
for /f "delims=" %%I in ('where node-red.cmd 2^>nul') do if not defined NODERED_EXE set "NODERED_EXE=%%I"
if not defined NODERED_EXE if exist "%APPDATA%\npm\node-red.cmd" set "NODERED_EXE=%APPDATA%\npm\node-red.cmd"

if not defined NODERED_EXE (
    echo [WARNING] Node-RED was not found. Skipping dashboard startup.
    goto start_engine
)

echo [INFO] Starting Node-RED Dashboard (http://127.0.0.1:1880/dashboard)...
start "Node-RED Dashboard" cmd /k "call "!NODERED_EXE!""
set "NR_READY=1"

rem -- 5. Start Detection Engine (if not already running) --------
:start_engine
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'detection_engine[\\/]main\.py' }) { exit 0 } else { exit 1 }" >nul 2>&1
if not errorlevel 1 (
    echo [OK] Detection Engine is already running.
    goto wait_web
)
echo [INFO] Starting IoT Cyberattack Detection Engine...
start "Detection Engine" cmd /k "!PYTHON_CMD! detection_engine\main.py"

rem -- 6. Wait for Node-RED (port 1880) and open Dashboard ------
:wait_web
for /L %%W in (1,1,15) do (
    netstat -ano 2>nul | findstr /R ":1880 .*LISTENING" >nul
    if not errorlevel 1 goto open_web
    timeout /t 1 /nobreak >nul
)
goto after_open

:open_web
echo [OK] Opening dashboard in browser (http://127.0.0.1:1880/dashboard)...
start "" "http://127.0.0.1:1880/dashboard"

:after_open
echo.
echo [OK] Project launched!
echo     - Detection Engine : running in separate window
echo     - Node-RED UI      : http://127.0.0.1:1880/dashboard
echo     - Node-RED Editor  : http://127.0.0.1:1880/
echo     - Logs             : logs\detection.log and logs\alerts.log
echo.

:menu
echo ============================================================
echo   Demo and Control Menu
echo ============================================================
echo   [1] Run Attack 1: Unauthorized Device (rogue_device.py)
echo   [2] Run Attack 2: Fake Sensor Data (fake_sensor_data.py)
echo   [3] Run Attack 3: MQTT Flood Attack (flood_attack.py)
echo   [4] Run All 3 Attacks sequentially (run_all_attacks.py)
echo   [5] Open Node-RED Dashboard (http://127.0.0.1:1880/dashboard)
echo   [6] Open Node-RED Editor    (http://127.0.0.1:1880/)
echo   [0] Exit launcher (background windows stay open)
echo ============================================================
set "CHOICE="
set /p "CHOICE=Select an option [0-6]: "

if "!CHOICE!"=="1" (
    !PYTHON_CMD! attack_simulator\rogue_device.py --count 5 --interval 2
    echo.
    goto menu
)
if "!CHOICE!"=="2" (
    !PYTHON_CMD! attack_simulator\fake_sensor_data.py --count 4
    echo.
    goto menu
)
if "!CHOICE!"=="3" (
    !PYTHON_CMD! attack_simulator\flood_attack.py --rate 150 --duration 8
    echo.
    goto menu
)
if "!CHOICE!"=="4" (
    !PYTHON_CMD! attack_simulator\run_all_attacks.py
    echo.
    goto menu
)
if "!CHOICE!"=="5" (
    start "" "http://127.0.0.1:1880/dashboard"
    goto menu
)
if "!CHOICE!"=="6" (
    start "" "http://127.0.0.1:1880/"
    goto menu
)
if "!CHOICE!"=="0" exit /b 0

echo Invalid choice. Please enter 0-6.
echo.
goto menu
