#!/bin/bash
# Voltran Ortak Hafıza başlatır (127.0.0.1:3925, sadece localhost)
# Kullanım: ./baslat.sh          ön planda çalıştırır (systemd bunu kullanır)
#           ./baslat.sh --arka   arka planda çalıştırır, .sunucu.pid yazar
cd "$(dirname "$0")" || exit 1
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
if python3 -c "import socket,sys; s=socket.socket(); sys.exit(0 if s.connect_ex(('127.0.0.1',3925))==0 else 1)"; then
  echo "Zaten çalışıyor: http://127.0.0.1:3925"
  exit 0
fi
if [ "$1" = "--arka" ]; then
  nohup python3 hafiza.py sunucu >> sunucu.log 2>&1 &
  echo $! > .sunucu.pid
  sleep 1
  echo "Başladı (pid $(cat .sunucu.pid)): http://127.0.0.1:3925"
else
  exec python3 hafiza.py sunucu
fi
