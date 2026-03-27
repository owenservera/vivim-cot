@echo off
echo ============================================================
echo   AITK Certificate Installation - Complete Fix
echo ============================================================
echo.
echo This will install the mitmproxy CA certificate to ALL required
echo Windows certificate stores for full browser trust.
echo.
echo You will see a UAC prompt - click YES to continue.
echo ============================================================
echo.
pause

REM Run PowerShell script with elevation
powershell -Command "Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass"
powershell -Command "& '%~dp0install-cert-complete.ps1'"

echo.
echo ============================================================
echo   Installation Complete!
echo ============================================================
echo.
echo IMPORTANT: You MUST restart ALL browsers for changes to take effect.
echo.
echo To verify:
echo   1. Close ALL browser windows completely
echo   2. Re-open your browser
echo   3. Visit https://chat.openai.com or any AI site
echo   4. The certificate warning should be gone
echo.
pause
