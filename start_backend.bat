@echo off
cd /d "%~dp0"
echo ==============================================
echo   YouDianDuo Web V3.0 (Agent + Crawler Pro)
echo ==============================================
set "NEED_REBUILD=0"
if not exist ".venv\Scripts\python.exe" (
    set "NEED_REBUILD=1"
) else (
    ".venv\Scripts\python.exe" -c "import flask, flask_cors, pandas, openpyxl, requests, bs4" >nul 2>&1
    if errorlevel 1 (
        echo [WARN] Updating or rebuilding .venv ...
        ".venv\Scripts\pip.exe" install -r requirements.txt >nul 2>&1
        if errorlevel 1 (
            rmdir /s /q ".venv"
            set "NEED_REBUILD=1"
        )
    )
)
if "%NEED_REBUILD%"=="1" (
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\pip.exe" install -r requirements.txt
)
".venv\Scripts\python.exe" bridge_server.py
pause
