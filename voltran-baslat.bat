@echo off
rem Voltran Solak baslat (Windows) - cift tikla
cd /d "%~dp0"
where py >nul 2>nul && (py voltran_baslat.py %* & goto :son)
python voltran_baslat.py %*
:son
pause
