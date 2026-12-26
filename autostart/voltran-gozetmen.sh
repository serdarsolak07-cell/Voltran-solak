#!/usr/bin/env bash
# Voltran Solak gozetmeni: modulleri baslatir, cokenleri kendiliginden yeniden baslatir.
# Kullanici panelden/durdur.sh ile bilerek durdurursa (.pid dosyasi silinir) yeniden baslatmaz.
set -u
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
V=/media/s/PROJELER/Voltran
LOG="$V/autostart/gozetmen.log"

logla() {
  if [ -f "$LOG" ] && [ "$(stat -c%s "$LOG" 2>/dev/null || echo 0)" -gt 262144 ]; then
    mv -f "$LOG" "$LOG.1" 2>/dev/null || true
  fi
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG"
}

bash "$V/autostart/voltran-baslat.sh" || true
logla "gozetmen basladi"

MODS=(
  "skill-mcp:.run/web.pid"
  "plugin-mcp:.run/plugin-mcp.pid"
  "tools-mcp:.run/tools-mcp.pid"
  "kod-mcp:.run/kod-mcp.pid"
  "gozcu-mcp:.run/gozcu-mcp.pid"
  "web-mcp:.run/web-mcp.pid"
  "model-mcp:.run/model-mcp.pid"
  "arama-mcp:.run/arama-mcp.pid"
  "talimat-mcp:.run/talimat-mcp.pid"
  "mobilerun:.run/mobil-mcp.pid"
  "bakim-mcp:.run/bakim-mcp.pid"
  "tarayici-mcp:.run/tarayici-mcp.pid"
  "devtools-mcp:.run/devtools-mcp.pid"
  "headroom-mcp:.run/headroom-mcp.pid"
  "parcalayici-mcp:.run/parcalayici-mcp.pid"
  "film-mcp:.run/film-mcp.pid"
  "dsbot-mcp:.run/dsbot-mcp.pid"
  "beyin-mcp:.run/beyin-mcp.pid"
)

while true; do
  sleep 15
  for item in "${MODS[@]}"; do
    mod="${item%%:*}"
    pidf="$V/$mod/${item##*:}"
    if [ -f "$pidf" ]; then
      pid="$(cat "$pidf" 2>/dev/null || true)"
      if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
        logla "$mod coktu (pid $pid), yeniden baslatiliyor"
        bash "$V/$mod/baslat.sh" --no-browser >/dev/null 2>&1 || true
      fi
    fi
  done
  if [ -f "$V/panel/panel.pid" ]; then
    ppid="$(cat "$V/panel/panel.pid" 2>/dev/null || true)"
    if [ -n "$ppid" ] && ! kill -0 "$ppid" 2>/dev/null; then
      logla "panel coktu (pid $ppid), yeniden baslatiliyor"
      bash "$V/panel/baslat.sh" >/dev/null 2>&1 || true
    fi
  fi
done
