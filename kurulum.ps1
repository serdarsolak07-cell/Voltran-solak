# Voltran Solak otomatik kurulum (Windows PowerShell)
# Kullanim: powershell -ExecutionPolicy Bypass -File kurulum.ps1
Set-Location $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) { py kurulum.py @args }
elseif (Get-Command python -ErrorAction SilentlyContinue) { python kurulum.py @args }
else { Write-Host "Python 3.10+ gerekli: https://www.python.org/downloads/" }
