#!/bin/sh
cd "$(dirname "$0")" || exit 1
export PYTHONHOME= PYTHONPATH=
if curl -s --max-time 2 http://127.0.0.1:3947/health >/dev/null 2>&1; then echo "DS Bot köprüsü zaten çalışıyor: http://127.0.0.1:3947"; exit 0; fi
nohup /usr/bin/python3 dsbot_mcp.py > kopru.log 2>&1 &
mkdir -p .run; echo $! > .run/dsbot-mcp.pid; echo $! > kopru.pid
sleep 1
curl -s --max-time 3 http://127.0.0.1:3947/health; echo
