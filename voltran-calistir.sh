#!/usr/bin/env bash
# Voltran Solak calistirici: modulleri + paneli baslatir, tarayicida acar.
# Zaten calisan parcalar ikinci kez acilmaz (her baslat.sh bunu kontrol eder).
set -u
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
V="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for m in skill-mcp plugin-mcp tools-mcp kod-mcp gozcu-mcp web-mcp model-mcp arama-mcp talimat-mcp mobilerun bakim-mcp tarayici-mcp devtools-mcp headroom-mcp parcalayici-mcp film-mcp dsbot-mcp beyin-mcp; do
  bash "$V/$m/baslat.sh" --no-browser >/dev/null 2>&1 || true
done
bash "$V/panel/baslat.sh" >/dev/null 2>&1 || true
# Panel hazir olana kadar bekle (en fazla ~15 saniye)
for _ in $(seq 1 60); do
  if python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3950/health',timeout=2)" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done
echo "Voltran Solak: http://127.0.0.1:3950"
if [ -n "${DISPLAY:-${WAYLAND_DISPLAY:-}}" ] && command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:3950" >/dev/null 2>&1 || true
fi
