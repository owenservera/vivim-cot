@echo off
echo ============================================
echo   AITK Certificate Reset - Starting Fresh
echo ============================================
echo.

echo Step 1: Removing ALL mitmproxy certs from Windows store...
certutil -delstore Root mitmproxy 2>nul
certutil -delstore Root 6182c17c79dd3cead46829ff490a405c1f771ddf 2>nul
certutil -delstore Root 59dfac7e8a661511e58824ceefa9bca9 2>nul
certutil -delstore Root 3b45e568 2>nul

echo Step 2: Removing old certificate files...
del /q "%USERPROFILE%\.mitmproxy\*.pem" 2>nul
del /q "%USERPROFILE%\.mitmproxy\*.cer" 2>nul
del /q "%USERPROFILE%\.mitmproxy\*.p12" 2>nul

echo Step 3: Generating fresh certificates...
echo (This will take a few seconds...)
py -c "import subprocess; subprocess.run(['mitmdump', '-p', '0', '-q'], timeout=3, capture_output=True)" 2>nul

echo Step 4: Installing new certificate...
certutil -addstore -f Root "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"

echo.
echo ============================================
echo   Verification
echo ============================================
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer" SHA1
echo.
echo Installed in store:
certutil -store Root | findstr /i "mitmproxy"

echo.
echo Done! Close ALL browser windows and restart.
pause
