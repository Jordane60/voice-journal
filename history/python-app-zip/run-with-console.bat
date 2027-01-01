@echo off
rem Same as run.bat but keeps a window open with log output, for troubleshooting.
cd /d "%~dp0"
.venv\Scripts\python.exe voice_journal.py
pause
