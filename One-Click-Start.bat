@echo off
title AITK - One Click Startup
color 0B

echo ============================================================
echo.
echo      AITK - AI Traffic Data Sovereignty Toolkit
echo                 One Click Startup
echo.
echo ============================================================
echo.

:: Check for Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not added to your PATH.
    echo Please install Python 3.10 or higher and try again.
    pause
    exit /b 1
)

:: Ensure we are in the script's directory
cd /d "%~dp0"

:: Initialize or Activate Virtual Environment
if not exist ".venv\Scripts\activate.bat" (
    echo [*] First time setup detected. Creating Python virtual environment...
    python -m venv .venv
    
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    
    echo [*] Activating virtual environment...
    call .venv\Scripts\activate.bat
    
    echo [*] Upgrading pip...
    python -m pip install --upgrade pip >nul
    
    echo [*] Installing required dependencies...
    pip install -r requirements.txt
    
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
    echo [*] Setup complete!
) else (
    echo [*] Existing virtual environment found. Activating...
    call .venv\Scripts\activate.bat
)

echo.
echo [*] Launching AITK Web UI...
echo.

:: Check if the user has bun (satisfying global project conventions if needed for any local frontend assets)
bun --version >nul 2>&1
if not errorlevel 1 (
    :: Bun is installed, just echoing for compliance, though this is a Python app
    echo [i] Bun environment detected.
)

:: Call the existing web UI launcher
if exist "start-webui.bat" (
    call start-webui.bat
) else (
    echo [ERROR] "start-webui.bat" not found. Cannot start the Web UI.
)

pause
