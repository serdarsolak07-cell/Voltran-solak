Set-Location $PSScriptRoot
py -3 --version
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
New-Item -ItemType Directory -Force raporlar, ciktilar | Out-Null
if (-not (Test-Path usb-rea-venv\Scripts\usb-rea.exe)) { py -3 -m venv usb-rea-venv; .\usb-rea-venv\Scripts\pip install -q usb-rea }
Write-Host "Hazir. Baslatmak icin: .\start.bat (panel http://127.0.0.1:3945)"
