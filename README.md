# Photo Stats
Read-only photo metadata dashboard (camera, lens, focal length, aperture, shutter, ISO, time habits...).
Switch between **Unique shots** (RAW+JPEG pairs counted once), **All files**, **RAW only** and **JPEG only**.

## Build the .exe (Windows 11)
1. Install Python 3.10+ (tick "Add to PATH").
2. Double-click `build.bat`. It installs dependencies, downloads ExifTool, and creates `dist\PhotoStats.exe`.
3. `PhotoStats.exe` is a single portable file - copy it anywhere.

Run from source without building: `run.bat`.

## Safety
Files are only read (ExifTool is run with -json and no write option). Nothing is written to the scanned folder.
The only file created is a cache at %APPDATA%\PhotoStats\cache.json, so re-scans are fast.
Uses Windows' built-in WebView2 for the window (present on Windows 11); falls back to your browser otherwise.

## Supported
RAW: CR2 CR3 NEF NRW ARW RAF ORF RW2 DNG PEF SRW 3FR and more. JPEG, HEIC, TIFF, PNG.
