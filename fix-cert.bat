@echo off
echo Deleting certificate by serial number...
certutil -delstore Root 6182c17c79dd3cead46829ff490a405c1f771ddf

echo Waiting...
timeout /t 2 >nul

echo Installing correct certificate...
certutil -addstore -f Root "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"

echo.
echo Verifying...
certutil -store Root | findstr /i mitmproxy

echo.
echo Done!
pause
