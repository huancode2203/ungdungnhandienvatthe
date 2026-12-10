@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call Cai-dat.cmd
if not exist ".venv\Scripts\python.exe" exit /b 1
curl.exe -fsS http://127.0.0.1:8765/ -o NUL 2>NUL
if not errorlevel 1 (
 start "" http://127.0.0.1:8765
 exit /b 0
)
start "" http://127.0.0.1:8765
".venv\Scripts\python.exe" app.py
if errorlevel 1 pause

