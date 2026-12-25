@echo off
rem Voltran Solak otomatik kurulum (Windows)
cd /d "%~dp0"
where py >nul 2>nul && (py -3 install.py %* & goto :eof)
where python >nul 2>nul && (python install.py %* & goto :eof)
echo Python 3 bulunamadi. Once https://www.python.org adresinden Python 3.9+ kurun.
pause
