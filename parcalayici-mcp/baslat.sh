#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run" "$ROOT/raporlar" "$ROOT/ciktilar"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3945/saglik',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3945 (zaten calisiyor)"; exit 0; fi
cd "$ROOT"
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH PARCALAYICI_PORT=3945 python3 "$ROOT/parcalayici.py" panel --port 3945 >>"$ROOT/.run/parcalayici-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/parcalayici-mcp.pid"
for _ in $(seq 1 60); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3945"
