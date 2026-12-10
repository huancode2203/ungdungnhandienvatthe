@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
set YOLO_CONFIG_DIR=%~dp0.yolo-config
".venv\Scripts\python.exe" train_full.py %*
exit /b %errorlevel%
