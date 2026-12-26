#!/bin/bash
unset LD_LIBRARY_PATH PYTHONHOME PYTHONPATH
cd "$(dirname "$0")"
# Panel cevap veriyor ama eski surumse (DS Bot butonu yoksa) yenile
if curl -s --max-time 2 http://127.0.0.1:3950/health >/dev/null 2>&1; then
  if curl -s --max-time 3 http://127.0.0.1:3950/ | grep -q dsbotbtn; then
    echo zaten-calisiyor; exit 0
  fi
  echo "eski panel bulundu, yenileniyor"
  fuser -k 3950/tcp 2>/dev/null || true
  for _ in $(seq 1 20); do
    curl -s --max-time 1 http://127.0.0.1:3950/health >/dev/null 2>&1 || break
    sleep 0.25
  done
fi
setsid nohup python3 panel.py > panel.log 2>&1 < /dev/null &
echo $! > panel.pid
sleep 1; echo http://127.0.0.1:3950
