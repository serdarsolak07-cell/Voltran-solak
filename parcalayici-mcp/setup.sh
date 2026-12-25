#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 --version
[ -f .env ] || cp .env.example .env
mkdir -p raporlar ciktilar
echo "Hazir. Baslatmak icin: ./start.sh  (panel http://127.0.0.1:3945)"
