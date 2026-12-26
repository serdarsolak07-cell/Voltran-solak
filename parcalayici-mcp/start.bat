@echo off
cd /d %~dp0
py -3 parcalayici.py panel --port 3945 || python parcalayici.py panel --port 3945
pause
