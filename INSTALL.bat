@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install --no-input -r requirements.txt
if errorlevel 1 goto fail
echo Installation complete. Run START.bat.
pause
exit /b 0
:fail
echo Installation failed. Install Python 3.12 x64 and check the Internet connection.
pause
exit /b 1
