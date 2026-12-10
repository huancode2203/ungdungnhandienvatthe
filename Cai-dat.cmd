@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
if exist "models\yolo26n-seg.pt" exit /b 0
if not exist models mkdir models
curl.exe -fL --retry 2 -o "models\download.tmp" "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n-seg.pt"
if errorlevel 1 exit /b 1
move /y "models\download.tmp" "models\yolo26n-seg.pt" >NUL
