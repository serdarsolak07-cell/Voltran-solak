#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 --version
[ -f .env ] || cp .env.example .env
mkdir -p raporlar ciktilar
[ -x usb-rea-venv/bin/usb-rea ] || { python3 -m venv usb-rea-venv && ./usb-rea-venv/bin/pip install -q usb-rea; }
echo "Hazir. Baslatmak icin: ./start.sh  (panel http://127.0.0.1:3945)"
