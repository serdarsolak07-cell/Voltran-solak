#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run" "$ROOT/.home"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import socket;socket.create_connection(('127.0.0.1',3944),timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3944/mcp (zaten calisiyor)"; exit 0; fi
BIN="$ROOT/../../headroom/.venv/bin/headroom"
[ -x "$BIN" ] || BIN="$(command -v headroom || true)"
if [ -z "${BIN:-}" ]; then echo "headroom bulunamadi: once kurun: python3 -m venv ../headroom/.venv && ../headroom/.venv/bin/pip install 'headroom-ai[proxy,mcp]'" >&2; exit 1; fi
cd /tmp
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH HOME="$ROOT/.home" "$BIN" mcp serve --transport http --host 127.0.0.1 --port 3944 --path /mcp >>"$ROOT/.run/headroom-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/headroom-mcp.pid"
for _ in $(seq 1 60); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3944/mcp"
