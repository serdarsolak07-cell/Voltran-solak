#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "==> AramaAjan otomatik kurulum"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 bulunamadı. Python 3.10+ kurun."
  exit 1
fi

PY=python3
if command -v python3.12 >/dev/null 2>&1; then
  PY=python3.12
fi

if [[ ! -d .venv ]]; then
  echo "==> sanal ortam (.venv) oluşturuluyor"
  "$PY" -m venv .venv
else
  echo "==> mevcut .venv kullanılacak"
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "==> .env yazıldı. DEEPSEEK_API_KEY ve isteğe bağlı GITHUB_TOKEN / HF_TOKEN ekleyin."
else
  echo "==> mevcut .env korundu"
fi

mkdir -p data downloads
echo "==> kurulum bitti"
echo "Çalıştırmak için: ./run.sh"
echo "Arayüz: http://127.0.0.1:1111"
