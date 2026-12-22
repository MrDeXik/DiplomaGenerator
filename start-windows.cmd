@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    call setup-windows.cmd || exit /b 1
)
".venv\Scripts\python.exe" main.py --gui
if not errorlevel 1 exit /b 0
pause
exit /b 1
