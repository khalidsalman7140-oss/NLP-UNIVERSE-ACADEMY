@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run INSTALL.bat first.
  pause
  exit /b 1
)
set "NLP_BIND=127.0.0.1"
if /I "%~1"=="LAN" set "NLP_BIND=0.0.0.0"
if exist .env.bat call .env.bat
echo Browse to http://127.0.0.1:8000 after startup.
".venv\Scripts\python.exe" -m uvicorn server:app --host %NLP_BIND% --port 8000 --workers 1
pause
