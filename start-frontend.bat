@echo off
echo Starting AITK Frontend Development Server...
cd /d "%~dp0webui"
call npm install
call npm run dev
