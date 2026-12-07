@echo off
REM CAN-Guard one-click run (SIMULATED DATA): set up, build data and models if missing, open the dashboard.
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Setting up environment ^(first run only^)...
    python -m venv .venv || (echo Python 3.11+ not found. & pause & exit /b 1)
    "%PY%" tasks.py setup || (pause & exit /b 1)
)

if not exist "artifacts\full\models.joblib" (
    echo Generating data and training models ^(first run only, about 2 min^)...
    "%PY%" tasks.py all || (pause & exit /b 1)
)

echo Opening dashboard at http://localhost:8501  ^(close this window to stop^)
"%PY%" tasks.py dashboard
pause
