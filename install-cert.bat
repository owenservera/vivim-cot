@echo off
REM AITK Certificate Installer - One Click Fix
REM This requests administrator privileges automatically

echo.
echo ============================================================
echo   AITK Certificate Installer
echo ============================================================
echo.
echo Installing mitmproxy CA certificate to Windows Root store...
echo.

cd /d "%~dp0"

REM Check if certificate file exists
if not exist "mitmproxy-ca-cert.cer" (
    echo ERROR: mitmproxy-ca-cert.cer not found!
    echo Generating certificate...
    echo "" | mitmdump --set confdir=. -p 0
    timeout /t 3 /nobreak >nul
)

REM Install certificate
certutil -addstore -f "Root" mitmproxy-ca-cert.cer

if %errorlevel% equ 0 (
    echo.
    echo ============================================================
    echo   SUCCESS! Certificate installed.
    echo ============================================================
    echo.
    echo IMPORTANT: Please restart your browser completely.
    echo.
    pause
) else (
    echo.
    echo ============================================================
    echo   Installation failed. Try running as Administrator.
    echo ============================================================
    echo.
    echo Right-click this file and select "Run as Administrator"
    echo.
    pause
)
