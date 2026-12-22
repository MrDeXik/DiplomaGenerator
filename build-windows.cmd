@echo off
setlocal
cd /d "%~dp0" || exit /b 1
call setup-windows.cmd || exit /b 1
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sysconfig, sys; sys.exit(0 if sysconfig.get_platform() == 'win-amd64' else 'Use a 64-bit x86 Windows Python environment to build this release.')" || goto :failed
"%PY%" -m pip install "pyinstaller>=6,<7" || goto :failed
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed --contents-directory "." --name DiplomaGenerator --add-data "assets:assets" --hidden-import openpyxl --collect-all pymupdf launcher.py || goto :failed
"%PY%" -c "import pathlib, shutil; p = pathlib.Path('release'); p.mkdir(exist_ok=True); tmp = shutil.make_archive(str(p / 'DiplomaGenerator-building'), 'zip', 'dist', 'DiplomaGenerator'); pathlib.Path(tmp).replace(p / 'DiplomaGenerator-Windows-x64.zip')" || goto :failed
echo Ready: release\DiplomaGenerator-Windows-x64.zip
exit /b 0

:failed
echo Build failed. See the error above.
pause
exit /b 1
