@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m pip install --upgrade pip
py -3.11 -m pip install -r requirements.txt
py -3.11 -m PyInstaller --clean --noconfirm --windowed --onefile --name Oxiw_Manager --add-data "data/oxiw_seed.json.gz;data" main.py
if errorlevel 1 (
  echo Build failed. See the error above.
  pause
  exit /b 1
)
echo.
echo Build complete: dist\Oxiw_Manager.exe
pause
