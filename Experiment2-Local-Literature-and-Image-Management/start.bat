@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
 echo Please create .venv first. See README.md
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m src.web.launch
if errorlevel 1 pause
