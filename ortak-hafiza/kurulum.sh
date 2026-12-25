#!/bin/bash
# Ortak Hafıza otomatik başlatma kurulumu (tek seferlik)
# Sunucu servisi + gece 02:00 uyku zamanlayıcısını kurar.
set -e
KAYNAK="$(cd "$(dirname "$0")" && pwd)"
HEDEF="$HOME/.config/systemd/user"
mkdir -p "$HEDEF"
cp "$KAYNAK/systemd/voltran-ortak-hafiza.service" "$HEDEF/"
cp "$KAYNAK/systemd/voltran-ortak-hafiza-uyku.service" "$HEDEF/"
cp "$KAYNAK/systemd/voltran-ortak-hafiza-uyku.timer" "$HEDEF/"
systemctl --user daemon-reload
systemctl --user enable --now voltran-ortak-hafiza.service
systemctl --user enable --now voltran-ortak-hafiza-uyku.timer
echo "Kuruldu:"
systemctl --user --no-pager --lines=0 status voltran-ortak-hafiza.service | head -3
systemctl --user list-timers --no-pager voltran-ortak-hafiza-uyku.timer
echo "Panel: http://127.0.0.1:3925"
