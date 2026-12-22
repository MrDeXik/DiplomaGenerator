@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "CHECK=import sys, sysconfig; sys.exit(0 if sys.version_info[:2] >= (3, 10) and sysconfig.get_platform() == 'win-amd64' else 1)"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "%CHECK%" >nul 2>nul
    if errorlevel 1 goto :broken
    goto :install
)

rem Prefer 3.13, then try the default Python 3 and the python command on PATH.
py -3.13 -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
    py -3.13 -m venv .venv || goto :failed
    goto :install
)
py -3 -c "%CHECK%" >nul 2>nul
if not errorlevel 1 (
    py -3 -m venv .venv || goto :failed
    goto :install
)
python -c "%CHECK%" >nul 2>nul
if errorlevel 1 goto :missing
python -m venv .venv || goto :failed

:install
".venv\Scripts\python.exe" -V
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :failed
exit /b 0

:broken
echo The existing .venv cannot run a compatible x64 interpreter.
echo Rename the .venv folder, then run this script again to create a fresh one.
goto :failed

:missing
echo Could not find x64 Python 3.10 or newer using py or python.
echo If Python 3.13 is installed, check that py -3.13 -V or python -V works in Command Prompt.

:failed
echo Setup failed. See the message above.
pause
exit /b 1
