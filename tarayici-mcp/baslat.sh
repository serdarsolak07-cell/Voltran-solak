#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run/tmp" "$ROOT/cikti"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import socket;socket.create_connection(('127.0.0.1',3942),timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3942/mcp (zaten calisiyor)"; exit 0; fi
setsid nohup env TMPDIR="$ROOT/.run/tmp" node "$ROOT/node_modules/@playwright/mcp/cli.js" --port 3942 --host 127.0.0.1 --headless --isolated --no-sandbox --browser chrome --executable-path /usr/bin/google-chrome --output-dir "$ROOT/cikti" --viewport-size 1280x800 >>"$ROOT/.run/tarayici-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/tarayici-mcp.pid"
for _ in $(seq 1 60); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3942/mcp"
