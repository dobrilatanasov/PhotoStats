# PhotoStats
Read-only EXIF dashboard for Windows. Analyze camera, lens, focal length, aperture, shutter speed and ISO across RAW and JPEG files.

Photo Stats analyzes a folder of photos and shows you how you actually shoot: which cameras and lenses you use most, your favourite focal lengths, and your habits with aperture, shutter speed and ISO.

Point it at any folder and it reads the metadata of every photo, then presents the results in a dark, interactive dashboard.

Features
RAW and JPEG aware. Switch instantly between Unique shots (RAW+JPEG pairs counted once), All files, RAW only and JPEG only.
Gear statistics. Shots per camera body and per lens, with serial numbers and shutter counts where the camera records them.
Focal length insights. A histogram of the focal lengths you use, with a 35mm-equivalent option so different sensor sizes can be compared.
Exposure habits. Aperture, shutter speed, ISO, exposure mode and metering mode.
When you shoot. Shots per month and a weekday-by-hour heatmap.
Click to filter. Click any camera or lens and the whole dashboard updates.
Extras. A photographer profile summary, personal records (highest ISO, longest exposure and more), flash and orientation usage, and a check for shots slower than the 1/focal-length rule.
Fast re-scans. Results are cached, so large libraries open quickly the second time.
Safe by design

Photo Stats is strictly read-only. It never modifies your photos, and it never writes anything into the folder it scans. The only file it creates is a small cache in your user profile.

Supported formats

RAW formats from Canon, Nikon, Sony, Fujifilm, Olympus, Panasonic, Pentax and others (CR2, CR3, NEF, ARW, RAF, ORF, RW2, DNG and more), plus JPEG, HEIC, TIFF and PNG.

Requirements

Windows 11 (the Windows 10 WebView2 runtime also works). No installation is needed: it's a single portable exe.

Built with

Python, ExifTool by Phil Harvey for metadata reading, and Chart.js for the charts.

Note for first run

Windows SmartScreen may show a warning for unsigned apps. Click More info, then Run anyway. The full source code is in this repository, so you can review it or build the exe yourself with build.bat.
