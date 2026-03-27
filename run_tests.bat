@echo off
REM Set SSL and PYTHONPATH environment variables for this session
set PYTHONPATH=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\src
set SSL_CERT_FILE=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem
set REQUESTS_CA_BUNDLE=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem
set CURL_CA_BUNDLE=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem

echo Environment variables set:
echo   PYTHONPATH=%PYTHONPATH%
echo   SSL_CERT_FILE=%SSL_CERT_FILE%
echo   REQUESTS_CA_BUNDLE=%REQUESTS_CA_BUNDLE%
echo.

REM Run the test suite
py -m src.aitk.test_capture %*
