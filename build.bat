@echo off
setlocal
cd /d "%~dp0"
echo === Photo Stats - building PhotoStats.exe ===
where python >nul 2>nul || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b 1)
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt || (pause & exit /b 1)

if not exist exiftool\exiftool.exe (
  echo Downloading ExifTool ^(metadata engine, read-only use^)...
  powershell -NoProfile -ExecutionPolicy Bypass -File get_exiftool.ps1
  if not exist exiftool\exiftool.exe (
    echo Could not download ExifTool automatically. Download the Windows 64-bit zip from https://exiftool.org/index.html
    echo and put exiftool.exe ^(renamed from exiftool^(-k^).exe^) and the exiftool_files folder into the "exiftool" folder here, then run build.bat again.
    pause & exit /b 1
  )
)

python -m PyInstaller --noconfirm --onefile --windowed --name PhotoStats ^
  --add-data "web;web" --add-data "exiftool;exiftool" --collect-all webview app.py
if errorlevel 1 (pause & exit /b 1)
echo.
echo Done!  Your app: dist\PhotoStats.exe
pause
