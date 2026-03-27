@echo off
REM AITK Web UI Launcher - Updated with proper environment setup
REM Version: 2.0.1

REM Set PYTHONPATH to include src directory
set PYTHONPATH=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\src

REM Set SSL certificate path for Python requests
if exist "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" (
    set SSL_CERT_FILE=%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem
)

REM Default port (use 8081 to avoid conflicts with EnterpriseDB on 8080)
if "%WEBUI_PORT%"=="" set WEBUI_PORT=8081

echo.
echo ============================================================
echo   AITK Web Control Panel
echo ============================================================
echo.
echo Starting server at http://127.0.0.1:%WEBUI_PORT%
echo Press Ctrl+C to stop
echo.
echo Certificate directory: %USERPROFILE%\.mitmproxy
echo PYTHONPATH: %PYTHONPATH%
echo SSL_CERT_FILE: %SSL_CERT_FILE%
echo.

py -m src.aitk.webui.app --port %WEBUI_PORT% %*
