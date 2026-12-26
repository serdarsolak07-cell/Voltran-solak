#!/usr/bin/env bash
# Voltran Solak durdurucu: paneli ve modulleri kapatir.
set -u
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
V="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$V/panel/durdur.sh" || true
for m in beyin-mcp film-mcp parcalayici-mcp headroom-mcp devtools-mcp tarayici-mcp bakim-mcp mobilerun talimat-mcp model-mcp arama-mcp web-mcp gozcu-mcp kod-mcp tools-mcp plugin-mcp skill-mcp; do
  bash "$V/$m/durdur.sh" >/dev/null 2>&1 || true
done
echo "Voltran Solak durduruldu."
