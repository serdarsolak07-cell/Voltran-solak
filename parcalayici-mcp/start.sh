#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec python3 parcalayici.py panel --port "${PARCALAYICI_PORT:-3945}"
