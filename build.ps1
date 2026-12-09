# TRED Windows Single-File Packaging Script
# Run inside the repository root directory

$ErrorActionPreference = "Stop"
$venvPy = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $venvPy)) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}

& $venvPy -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "pip install failed with exit code $LASTEXITCODE" }

Write-Host "Building TRED.exe via PyInstaller..."
& $venvPy -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --onefile `
    --name "TRED" `
    --icon "frontend\assets\tred_icon.ico" `
    --add-data "frontend;frontend" `
    --add-data "backend\catalog_snapshot.json;backend" `
    --add-data "backend\luts;backend\luts" `
    --add-data "backend\spectral_data;backend\spectral_data" `
    --add-data "backend\bin\tred_wpd_ptp.exe;backend\bin" `
    --exclude-module pythoncom `
    --exclude-module pywintypes `
    --exclude-module win32com `
    --exclude-module win32api `
    --exclude-module win32gui `
    --exclude-module win32con `
    --exclude-module PyQt5 `
    --exclude-module PyQt6 `
    --exclude-module PySide2 `
    --exclude-module PySide6 `
    --exclude-module qtpy `
    --exclude-module tkinter `
    --exclude-module matplotlib `
    --exclude-module pandas `
    --exclude-module torch `
    --exclude-module torchvision `
    --exclude-module torchaudio `
    --exclude-module tensorflow `
    --exclude-module cefpython3 `
    --exclude-module gi `
    --exclude-module playwright `
    --exclude-module IPython `
    --exclude-module notebook `
    --exclude-module pytest `
    main.py

if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
if (-not (Test-Path "dist\TRED.exe")) { throw "Build finished but dist\TRED.exe was not created!" }

$sizeMB = [math]::Round((Get-Item "dist\TRED.exe").Length / 1MB, 2)
Write-Host "Done! Output: dist\TRED.exe ($sizeMB MB)"
