#!/usr/bin/env bash
# Voltran Solak otomatik kurulum (Linux/macOS)
set -u
cd "$(dirname "$0")"
PY="$(command -v python3.12 || command -v python3 || true)"
if [ -z "$PY" ]; then echo "Python 3.10+ gerekli: https://www.python.org/downloads/"; exit 1; fi
exec "$PY" kurulum.py "$@"
