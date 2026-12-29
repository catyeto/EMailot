@echo off
cd /d "%~dp0"
echo ======================================================
echo   Install Optional Playwright Browser Crawler Engine
echo ======================================================
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)
".venv\Scripts\pip.exe" install playwright
if errorlevel 1 (
    echo [ERROR] Failed to install playwright.
    pause
    exit /b 1
)
echo [INFO] Installing Chromium fallback (optional if Chrome/Edge is already installed)...
".venv\Scripts\python.exe" -m playwright install chromium
echo [DONE] Playwright browser crawler is ready! Restart start_backend.bat to use.
pause
