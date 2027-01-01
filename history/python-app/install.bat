@echo off
setlocal
cd /d "%~dp0"
echo === Voice Journal setup ===

where py >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup, then run this file again.
  pause & exit /b 1
)

if not exist .venv (
  echo Creating a private Python environment in .venv ...
  py -3.12 -m venv .venv 2>nul || py -3 -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || (echo Install failed. & pause & exit /b 1)

where nvidia-smi >nul 2>nul
if not errorlevel 1 (
  echo NVIDIA graphics card found: installing GPU libraries, about 1 GB ...
  python -m pip install -r requirements-gpu.txt
)

echo.
echo Done. Start the app with run.bat. The first start downloads the speech model,
echo which takes a few minutes. A microphone icon appears in the system tray.
pause
