# Sets up .\exiftool from the official ExifTool Windows zip.
# SourceForge blocks scripted downloads (HTTP 403), so the zip is downloaded by your browser instead.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Find-Zip {
  $dirs = @((Get-Location).Path, (Join-Path $env:USERPROFILE 'Downloads'))
  foreach ($d in $dirs) {
    $z = Get-ChildItem -Path $d -Filter 'exiftool-*_64.zip' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($z) { return $z.FullName }
  }
  return $null
}

$zip = Find-Zip
if (-not $zip) {
  $ver = '13.64'
  try { $v = (Invoke-WebRequest 'https://exiftool.org/ver.txt' -UseBasicParsing).Content.Trim(); if ($v -match '^\d+\.\d+$') { $ver = $v } } catch {}
  Write-Host ''
  Write-Host "Opening your browser to download ExifTool $ver (64-bit zip) ..."
  Start-Process "https://sourceforge.net/projects/exiftool/files/exiftool-${ver}_64.zip/download"
  Read-Host 'When the download has finished, press Enter here'
  $zip = Find-Zip
  if (-not $zip) {
    Write-Host 'Zip not found. Opening the ExifTool home page - click the Windows 64-bit link.'
    Start-Process 'https://exiftool.org/index.html'
    Read-Host 'When the download has finished, press Enter here'
    $zip = Find-Zip
  }
}
if (-not $zip) { exit 1 }

Write-Host "Using $zip"
if (Test-Path et_tmp) { Remove-Item et_tmp -Recurse -Force }
Expand-Archive $zip -DestinationPath et_tmp -Force
$exe = Get-ChildItem et_tmp -Recurse -Filter 'exiftool(-k).exe' | Select-Object -First 1
$files = Get-ChildItem et_tmp -Recurse -Directory -Filter 'exiftool_files' | Select-Object -First 1
if (-not $exe -or -not $files) { Write-Host 'Unexpected zip contents.'; exit 1 }
New-Item -ItemType Directory -Force exiftool | Out-Null
Copy-Item $exe.FullName 'exiftool\exiftool.exe' -Force
Copy-Item $files.FullName 'exiftool\exiftool_files' -Recurse -Force
Remove-Item et_tmp -Recurse -Force
Write-Host 'ExifTool ready.'
