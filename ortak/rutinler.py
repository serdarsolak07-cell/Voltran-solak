"""Zamanli rutinler: JSON tanim, vadesi geleni isaretle, etkinlik akisina yaz.
Rutin calistirma beyne gorev olarak birakilir; burada yalnizca zamanlama/bildirim var."""
import json, time, uuid
from pathlib import Path
VOLTRAN = Path(__file__).resolve().parent.parent
DOSYA = VOLTRAN / "data" / "rutinler.json"
def _oku():
    try: return json.loads(DOSYA.read_text(encoding="utf-8"))
    except Exception: return []
def _yaz(liste):
    DOSYA.parent.mkdir(parents=True, exist_ok=True)
    DOSYA.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
def listele(): return _oku()
def ekle(ad, gorev, aralik_dakika=None, saat=None):
    """aralik_dakika: her N dakika; saat: 'HH:MM' her gun."""
    rutin = {"id": uuid.uuid4().hex[:8], "ad": str(ad)[:80], "gorev": str(gorev)[:500],
             "aralik_dakika": int(aralik_dakika) if aralik_dakika else None,
             "saat": saat, "aktif": True, "son_calisma": None, "olusturma": time.time()}
    liste = _oku(); liste.append(rutin); _yaz(liste); return rutin
def sil(rid):
    liste = [r for r in _oku() if r.get("id") != rid]; _yaz(liste); return True
def vadesi_gelenler(simdi=None):
    simdi = simdi or time.time(); gelen = []
    for r in _oku():
        if not r.get("aktif"): continue
        son = r.get("son_calisma") or r.get("olusturma") or 0
        if r.get("aralik_dakika") and simdi - son >= r["aralik_dakika"] * 60:
            gelen.append(r)
        elif r.get("saat"):
            lt = time.localtime(simdi)
            hedef = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday,
                                 int(r["saat"][:2]), int(r["saat"][3:5]), 0, 0, 0, -1))
            if simdi >= hedef and son < hedef: gelen.append(r)
    return gelen
def calisti_isaretle(rid, simdi=None):
    liste = _oku()
    for r in liste:
        if r.get("id") == rid: r["son_calisma"] = simdi or time.time()
    _yaz(liste)
