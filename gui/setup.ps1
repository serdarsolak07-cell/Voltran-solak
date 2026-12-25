# Voltran Solak otomatik kurulum (Windows PowerShell)
Set-Location $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) { py -3 install.py @args }
elseif (Get-Command python -ErrorAction SilentlyContinue) { python install.py @args }
else { Write-Host "Python 3 bulunamadi. Once Python 3.9+ kurun." }
