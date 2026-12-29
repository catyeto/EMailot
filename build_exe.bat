@echo off
cd /d "%~dp0"
echo === Building YouDianDuo.exe (Windows) ===
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment .venv.
        pause
        exit /b 1
    )
)
".venv\Scripts\pip.exe" install -r requirements.txt pyinstaller pillow
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
".venv\Scripts\pyinstaller.exe" --noconfirm --onefile --name "YouDianDuo" --icon "static\icons\icon128.png" --add-data "static;static" bridge_server.py
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed. Please check the log above.
    pause
    exit /b 1
)
echo [DONE] dist\YouDianDuo.exe
pause
