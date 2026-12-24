#!/bin/bash
cd "$(dirname "$0")"
[ -f panel.pid ] && kill "$(cat panel.pid)" 2>/dev/null && rm -f panel.pid && echo "Panel durduruldu" || echo "Panel çalışmıyor"
