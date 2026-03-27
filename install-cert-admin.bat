@echo off
echo ============================================
echo   AITK Certificate Installation
echo ============================================
echo.

echo Removing old mitmproxy certificates...
certutil -delstore Root mitmproxy 2>nul
if %errorlevel% equ 0 echo   Old certificates removed.

echo.
echo Installing new certificate...
certutil -addstore -f Root "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"
if %errorlevel% equ 0 (
    echo   Certificate installed successfully!
) else (
    echo   Installation failed with error %errorlevel%
)

echo.
echo Verifying installation...
certutil -store Root | findstr /i "mitmproxy"
if %errorlevel% equ 0 (
    echo   Certificate found in store!
) else (
    echo   Certificate NOT found in store.
)

echo.
echo Hash verification:
echo PEM file hash:
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" SHA1
echo.
echo Done! Please restart your browser.
pause
