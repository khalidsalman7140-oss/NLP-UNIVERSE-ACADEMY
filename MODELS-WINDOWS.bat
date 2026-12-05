@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe exit /b 1
.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements-models.txt
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe fetch_models.py
pause
