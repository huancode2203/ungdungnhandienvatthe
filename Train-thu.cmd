@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call Cai-dat.cmd
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" prepare.py
if errorlevel 1 goto done
".venv\Scripts\python.exe" train.py
:done
pause
