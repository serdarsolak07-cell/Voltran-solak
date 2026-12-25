"""Voltran ortak etkinlik akisi: arka plan isleri panele buradan gorunur."""
import json, os, time
from pathlib import Path
VOLTRAN = Path(__file__).resolve().parent.parent
DOSYA = VOLTRAN / "data" / "etkinlik.jsonl"
def yaz(kaynak, olay, detay="", **ek):
    kayit = {"zaman": time.time(), "kaynak": str(kaynak), "olay": str(olay), "detay": str(detay)[:500]}
    kayit.update({k: v for k, v in ek.items() if k not in kayit})
    try:
        DOSYA.parent.mkdir(parents=True, exist_ok=True)
        with open(DOSYA, "a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        if DOSYA.stat().st_size > 2_000_000:
            satirlar = DOSYA.read_text(encoding="utf-8", errors="ignore").splitlines()[-2000:]
            DOSYA.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    except OSError:
        pass
    return kayit
def oku(limit=100):
    if not DOSYA.exists(): return []
    out = []
    for satir in DOSYA.read_text(encoding="utf-8", errors="ignore").splitlines()[-max(1, int(limit)):]:
        try: out.append(json.loads(satir))
        except Exception: pass
    return list(reversed(out))
