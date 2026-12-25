#!/usr/bin/env bash
# Bir kez calistir: acilista otomatik baslatmayi kurar (sudo gerekmez)
set -euo pipefail
V=/media/s/PROJELER/Voltran
mkdir -p "$HOME/.config/systemd/user" "$HOME/.config/autostart"
cp "$V/autostart/voltran-solak.service" "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable voltran-solak.service
# Yedek yol: masaustu oturumu acilisinda da baslat
cat > "$HOME/.config/autostart/voltran-solak.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Voltran Solak
Exec=/bin/bash $V/autostart/voltran-baslat.sh
X-GNOME-Autostart-enabled=true
DESK
# IPTV her gece 02:00 guncelleme (kapaliysa acilista telafi: Persistent)
cp /media/s/PROJELER/iptv/voltran-iptv-guncelle.service \
   /media/s/PROJELER/iptv/voltran-iptv-guncelle.timer \
   "$HOME/.config/systemd/user/" 2>/dev/null || true
systemctl --user daemon-reload
systemctl --user enable --now voltran-iptv-guncelle.timer 2>/dev/null || true
cp /media/s/PROJELER/iptv/IPTV.desktop "$HOME/Desktop/" 2>/dev/null || \
  cp /media/s/PROJELER/iptv/IPTV.desktop "$HOME/Masaüstü/" 2>/dev/null || true
chmod +x "$HOME/Desktop/IPTV.desktop" 2>/dev/null || true
echo "Kuruldu: Voltran bilgisayar acilisinda kendiliginden baslayacak."
echo "Simdi baslatmak icin: systemctl --user start voltran-solak.service"
