#!/bin/sh
cd "$(dirname "$0")" || exit 1
[ -f kopru.pid ] && kill $(cat kopru.pid) 2>/dev/null
pkill -f "dsbot_mcp.py" 2>/dev/null
echo durduruldu

fuser -k 3950/tcp 2>/dev/null || true
