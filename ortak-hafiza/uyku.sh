#!/bin/bash
# Gece uyku: kuru calistirma varsayilan. Gercek uygulama icin: ./uyku.sh --uygula
# Ozet motoru config.json'da ayarlanmadan silme/tasima yapilmaz, sadece rapor uretilir.
cd "$(dirname "$0")"
mkdir -p yedekler
cp hafiza.db "yedekler/hafiza-$(date +%Y%m%d-%H%M%S).db" 2>/dev/null || true
ls -t yedekler/hafiza-*.db 2>/dev/null | tail -n +15 | xargs -r rm -f
exec env -u PYTHONHOME -u PYTHONPATH python3 hafiza.py uyku "$@"
