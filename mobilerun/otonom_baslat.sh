#!/usr/bin/env bash
# Voltran otonom oyun dongusu - kolay baslatma sarmalayicisi.
# Kullanim:  ./otonom_baslat.sh [--mod hibrit|yerel|bulut] [--max-adim N] [--kuru-calistir] ...
# Durdurmak: touch /tmp/voltran-otonom-dur
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DUR="/tmp/voltran-otonom-dur"
echo "Voltran otonom oyun dongusu baslatiliyor."
echo "Durdurmak icin: touch /tmp/voltran-otonom-dur"
if [ -e "$DUR" ]; then
  echo "Not: eski durdurma dosyasi ($DUR) bulundu, yeni baslangic icin kaldiriliyor."
  rm -f "$DUR"
fi
cd "$ROOT"
exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$ROOT/.venv/bin/python" "$ROOT/otonom_oyun.py" "$@"
