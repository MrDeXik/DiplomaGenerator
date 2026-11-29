@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto :failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :failed
exit /b 0

:failed
echo Setup failed. Install 64-bit Python 3.12 with the Windows py launcher, then retry.
pause
exit /b 1
