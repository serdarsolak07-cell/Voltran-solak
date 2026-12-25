@echo off
rem Voltran Solak otomatik kurulum (Windows) - cift tikla
cd /d "%~dp0"
where py >nul 2>nul && (py kurulum.py %* & goto :son)
where python >nul 2>nul && (python kurulum.py %* & goto :son)
echo Python 3.10+ gerekli: https://www.python.org/downloads/
echo Kurulumda "Add python.exe to PATH" secenegini isaretle.
:son
pause
