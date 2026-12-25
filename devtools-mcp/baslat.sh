#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run/tmp"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import socket;socket.create_connection(('127.0.0.1',3943),timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3943/mcp (zaten calisiyor)"; exit 0; fi
setsid nohup env TMPDIR="$ROOT/.run/tmp" "$ROOT/node_modules/.bin/mcp-proxy" --host 127.0.0.1 --port 3943 --server stream --streamEndpoint /mcp -- node "$ROOT/node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js" --slim --headless --isolated --executablePath=/usr/bin/google-chrome --no-usage-statistics --no-performance-crux --chromeArg=--no-sandbox >>"$ROOT/.run/devtools-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/devtools-mcp.pid"
for _ in $(seq 1 60); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3943/mcp"
