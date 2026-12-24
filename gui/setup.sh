#!/bin/bash
# Voltran Solak otomatik kurulum (Linux / macOS)
set -e
cd "$(dirname "$0")"
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
PY="$(command -v python3 || command -v python)"
if [ -z "$PY" ]; then echo "Python 3 bulunamadı. Önce Python 3.9+ kurun."; exit 1; fi
exec "$PY" install.py "$@"
