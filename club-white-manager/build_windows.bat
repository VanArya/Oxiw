@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m pip install --upgrade pip
if errorlevel 1 goto fail
py -3.11 -m pip install -r requirements.txt
if errorlevel 1 goto fail
py -3.11 -m PyInstaller --clean --noconfirm --windowed --onefile --hidden-import arabic_reshaper --hidden-import bidi.algorithm --name Oxiw_Manager --add-data "data/oxiw_seed.json.gz;data" --add-data "data/ClubWhite_Main_Source.xlsx;data" --add-data "data/ClubWhite_Checklist_Source.xlsx;data" main.py
if errorlevel 1 goto fail
if not exist dist\Oxiw_Manager.exe goto fail
echo.
echo Build complete: dist\Oxiw_Manager.exe
pause
exit /b 0
:fail
echo.
echo Build failed. See the error above.
pause
exit /b 1
