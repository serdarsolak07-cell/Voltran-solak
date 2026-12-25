#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -d .venv ]]; then
  echo ".venv yok. Önce ./install.sh çalıştırın."
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate
export PYTHONPATH="$(pwd)"

HOST="${HOST:-127.0.0.1}"
REQUESTED_PORT="${PORT:-1111}"

# 1111 doluysa yakındaki ilk boş portu seç (1111-1130).
PORT="$(python - "$REQUESTED_PORT" <<'PY'
import socket
import sys

start = int(sys.argv[1])
for candidate in range(start, start + 20):
    sock = socket.socket()
    # TIME_WAIT soketleri portu dolu göstermesin; gerçek dinleyici hâlâ yakalanır.
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("127.0.0.1", candidate))
    except OSError:
        continue
    finally:
        sock.close()
    print(candidate)
    raise SystemExit(0)
print("", end="")
PY
)"

if [[ -z "$PORT" ]]; then
  echo "1111-${REQUESTED_PORT} aralığında boş port bulunamadı."
  exit 1
fi

if [[ "$PORT" != "$REQUESTED_PORT" ]]; then
  echo "Port $REQUESTED_PORT dolu; $PORT kullanılıyor."
fi

echo "AramaAjan → http://${HOST}:${PORT}"
exec python -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
