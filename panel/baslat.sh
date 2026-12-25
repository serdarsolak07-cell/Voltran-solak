#!/bin/bash
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
cd "$(dirname "$0")"
curl -s -o /dev/null http://127.0.0.1:3950/health && { echo zaten-calisiyor; exit 0; }
setsid nohup python3 panel.py > panel.log 2>&1 < /dev/null &
echo $! > panel.pid
sleep 1; echo http://127.0.0.1:3950
