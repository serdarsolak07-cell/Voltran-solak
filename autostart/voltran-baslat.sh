#!/usr/bin/env bash
# Voltran Solak: butun parcalar + panel (bilgisayar acilisinda)
set -u
V=/media/s/PROJELER/Voltran
for m in skill-mcp plugin-mcp tools-mcp kod-mcp gozcu-mcp web-mcp model-mcp arama-mcp talimat-mcp mobilerun bakim-mcp tarayici-mcp devtools-mcp headroom-mcp parcalayici-mcp film-mcp dsbot-mcp beyin-mcp; do
  bash "$V/$m/baslat.sh" --no-browser >/dev/null 2>&1 || true
done
bash "$V/panel/baslat.sh" >/dev/null 2>&1 || true
# Tailscale yayini kalici: sadece tailnet, https 3950 -> panel 3950
if command -v tailscale >/dev/null 2>&1; then
  tailscale serve --bg --https=3950 http://127.0.0.1:3950 >/dev/null 2>&1 || true
fi
# IPTV telafi: son guncelleme en son 02:00'den eskiyse simdi guncelle
IPTV=/media/s/PROJELER/iptv
if [ -f "$IPTV/guncelle.py" ]; then
  if env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 - "$IPTV" <<'PYEOF'
import sys, time
from pathlib import Path
p = Path(sys.argv[1]) / "son-guncelleme.txt"
son = p.stat().st_mtime if p.exists() else 0
simdi = time.localtime()
bugun_iki = time.mktime((simdi.tm_year, simdi.tm_mon, simdi.tm_mday,
                         2, 0, 0, 0, 0, -1))
if time.time() < bugun_iki:
    bugun_iki -= 86400
raise SystemExit(0 if son < bugun_iki else 1)
PYEOF
  then
    nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH \
      python3 "$IPTV/guncelle.py" >>"$IPTV/guncelle.log" 2>&1 &
  fi
fi
echo "Voltran Solak baslatildi: http://127.0.0.1:3950"
