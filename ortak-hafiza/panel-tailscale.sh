#!/bin/bash
# Paneli SADECE tailnet icine acar (Tailscale Serve). Funnel YOK, internete acilmaz.
# Bu script henuz calistirilmadi; Serdar onayi ile calistirilacak.
# Uyari: panelde kimlik dogrulama yok; tailnet'e erisen herkes paneli kullanabilir.
set -e
tailscale serve --bg --https=3925 http://127.0.0.1:3925
tailscale serve status
# Kapatmak icin: tailscale serve --https=3925 off
