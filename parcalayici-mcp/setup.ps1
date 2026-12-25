Set-Location $PSScriptRoot
py -3 --version
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
New-Item -ItemType Directory -Force raporlar, ciktilar | Out-Null
Write-Host "Hazir. Baslatmak icin: .\start.bat (panel http://127.0.0.1:3945)"
