# Voltran otomatik baslatma

- `voltran-baslat.sh`: skill/plugin/tools/kod/gozcu/web/model/beyin
  parcalarini + paneli (3950) baslatir, Tailscale serve https 3950
  yayinini (sadece tailnet) tazeler. Zaten calisanlara dokunmaz.
- Kurulum (bir kez, sudo yok): `bash kur.sh`
  systemd user servisi + masaustu autostart yedegi kurar.
- Durum: `systemctl --user status voltran-solak.service`
- Kapatmak: `systemctl --user disable voltran-solak.service` ve
  `rm ~/.config/autostart/voltran-solak.desktop`
