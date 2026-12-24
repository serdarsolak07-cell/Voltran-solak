#!/bin/bash
# Voltran Ortak Hafıza durdurur (sadece bu kopyanın süreci)
cd "$(dirname "$0")" || exit 1
if [ -f .sunucu.pid ]; then
  PID=$(cat .sunucu.pid)
  if kill -0 "$PID" 2>/dev/null && grep -qa "hafiza.py" "/proc/$PID/cmdline" 2>/dev/null; then
    kill "$PID"; rm -f .sunucu.pid; echo "Durduruldu (pid $PID)"; exit 0
  fi
  rm -f .sunucu.pid
fi
PID=$(ss -tlnp 2>/dev/null | grep "127.0.0.1:3925" | grep -oP "pid=\K[0-9]+" | head -1)
if [ -n "$PID" ] && grep -qa "Voltran/ortak-hafiza" "/proc/$PID/cmdline" 2>/dev/null; then
  kill "$PID"; echo "Durduruldu (pid $PID)"
else
  echo "Çalışan Voltran ortak-hafiza bulunamadı (3925 boş ya da süreç bizim değil)."
fi
