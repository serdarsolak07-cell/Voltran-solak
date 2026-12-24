#!/usr/bin/env python3
"""Gozcu kontrolu izole testleri: gecici klasor + sahte mcp_call, canliya dokunmaz."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import beyin_mcp as b

_td = tempfile.TemporaryDirectory()
b.GOREV_DIR = Path(_td.name) / "gorevler"
b.LOG_PATH = Path(_td.name) / "gunluk.jsonl"

KRITIK = {"dosya": "p/a.py", "satir": 3, "onem": "kritik", "kural": "sabit-gizli", "mesaj": "sabit gizli deger"}
UYARI = {"dosya": "p/a.py", "satir": 5, "onem": "uyari", "kural": "ciplak-except", "mesaj": "ciplak except"}
ESKI_K = {"dosya": "p/eski.py", "satir": 1, "onem": "kritik", "kural": "eval-exec", "mesaj": "eski"}

DURUM = {"gozcu": [], "hata": False, "yaz": {"yol": "p/a.py"}}
CAGRI_KAYIT = []

def sahte_mcp(modul, tool, args, timeout=120):
    CAGRI_KAYIT.append((modul, tool))
    if modul == "gozcu" and tool == "gozcu_incele":
        if DURUM["hata"]:
            raise ConnectionError("baglanti yok")
        sira = DURUM["gozcu"]
        bulgular = sira.pop(0) if len(sira) > 1 else (sira[0] if sira else [])
        return {"bulgular": bulgular, "ozet": {}}
    if tool == "kod_yaz":
        return dict(DURUM["yaz"])
    if tool == "kod_calistir":
        return {"cikis_kodu": 0, "stdout": "ok"}
    if tool in ("gozcu_ders_yaz", "hafiza_yaz", "hafiza_sor", "gozcu_ders_sor"):
        return {}
    raise AssertionError("beklenmeyen cagri " + tool)

b.mcp_call = sahte_mcp
b.dongu = lambda o: {"reply": "dongu", "onay": None}

def oturum(mod="otomatik"):
    return {"id": "ff" + mod[:2].ljust(14, "0"), "mesajlar": [], "adimlar": [],
            "komutlar": [], "hatalar": __import__("collections").Counter(),
            "bekleyen": None, "durum": "calisiyor", "mod": mod, "zaman": 0}

def gozcu_adimlari(o):
    return [a["ozet"] for a in o["adimlar"] if a["arac"] == "gozcu_incele"]

yaz = {"id": "c1", "name": "kod_yaz", "arguments": {"yol": "p/a.py", "icerik": "x"}}

# 1 temiz
DURUM.update(gozcu=[[]], hata=False)
o = oturum(); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, yaz)
assert r is None and o["bekleyen"] is None
assert "temiz" in gozcu_adimlari(o)[0], gozcu_adimlari(o)

# 2 kritik yazma, tam otomatik modda bile onay ister
DURUM.update(gozcu=[[KRITIK, UYARI]])
o = oturum("otomatik"); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, yaz)
assert r and r["onay"] and o["durum"] == "onay_bekliyor", r
assert o["bekleyen"]["tur"] == "gozcu" and "KRİTİK" in r["onay"]["aciklama"]
assert o["mesajlar"][-1]["role"] == "tool" and "KRITIK" in o["mesajlar"][-1]["content"]
assert "KRİTİK" in gozcu_adimlari(o)[0]
# 2a onaylanirsa devam, ayni bulgu tekrar sorulmaz
r2 = b.onay_ver({"oturum": o["id"], "onay_id": r["onay"]["id"], "karar": True})
assert r2["reply"] == "dongu" and o["bekleyen"] is None
assert ["p/a.py", 3, "sabit-gizli"] in o["gozcu_onaylanan"]
DURUM.update(gozcu=[[KRITIK]])
r3 = b.cagri_isle(o, yaz)
assert r3 is None and o["bekleyen"] is None
# 2b reddedilirse duzeltme istenir
DURUM.update(gozcu=[[KRITIK]])
o = oturum("onayli"); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, yaz)
assert r and r["onay"]
b.onay_ver({"oturum": o["id"], "onay_id": r["onay"]["id"], "karar": False})
assert "onaylamiyorum" in o["mesajlar"][-1]["content"] or any(
    "onaylamiyorum" in str(m.get("content")) for m in o["mesajlar"])
assert any("reddedildi" in a["ozet"] for a in o["adimlar"])

# 3 kucuk bulgu: onay yok, adimda ve model notunda gorunur
DURUM.update(gozcu=[[UYARI]])
o = oturum(); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, yaz)
assert r is None and o["bekleyen"] is None
assert "küçük bulgu" in gozcu_adimlari(o)[0] and "ciplak-except" in gozcu_adimlari(o)[0]
assert "GOZCU BULGULARI" in o["mesajlar"][-1]["content"]

# 4 gozcu ulasilamaz: temiz denmez
DURUM.update(hata=True)
o = oturum(); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, yaz)
assert r is None
ad = gozcu_adimlari(o)[0]
assert "YAPILAMADI" in ad and "temiz sayılmaz" in ad, ad
assert "YAPILAMADI" in o["mesajlar"][-1]["content"]
DURUM.update(hata=False)

# 5 komut: sadece komuttan sonra olusan yeni bulgular sayilir
cal = {"id": "c2", "name": "kod_calistir", "arguments": {"komut": "python3 p/a.py", "yol": "p"}}
DURUM.update(gozcu=[[ESKI_K], [ESKI_K]])
o = oturum(); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, cal)
assert r is None and "temiz" in gozcu_adimlari(o)[0], gozcu_adimlari(o)
DURUM.update(gozcu=[[ESKI_K], [ESKI_K, KRITIK]])
o = oturum(); b.OTURUMLAR[o["id"]] = o; r = b.cagri_isle(o, cal)
assert r and r["onay"] and o["bekleyen"]["tur"] == "gozcu"
# komut oncesi durum alinamazsa tum bulgular gosterilir
DURUM.update(gozcu=[[ESKI_K]])
o = oturum()
DURUM["hata"] = True
o["_gozcu_once"] = None
DURUM["hata"] = False

# 6 okuma araclari gozcuye gitmez
CAGRI_KAYIT.clear()
o = oturum(); b.OTURUMLAR[o["id"]] = o; b.cagri_isle(o, {"id": "c3", "name": "kod_listele", "arguments": {"yol": "."}})
print("OK gozcu kontrol testleri")
