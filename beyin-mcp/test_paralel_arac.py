#!/usr/bin/env python3
"""Otomatik arac yurutme testleri: bagimsiz okuma paralel, bagimli/yazma sirali."""
import collections, sys, tempfile, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import beyin_mcp as b

_td = tempfile.TemporaryDirectory()
b.GOREV_DIR = Path(_td.name) / "gorevler"
b.LOG_PATH = Path(_td.name) / "gunluk.jsonl"

def cagri(cid, ad, **args):
    return {"id": cid, "name": ad, "arguments": args}

def oturum(mod="otomatik", kuyruk=()):
    return {"id": "paraleltest00001", "mesajlar": [], "adimlar": [],
            "komutlar": [], "hatalar": collections.Counter(),
            "bekleyen": None, "kuyruk": list(kuyruk), "durum": "calisiyor",
            "mod": mod, "zaman": 0, "iptal": False}

# 1. Gruplama: bagimsiz okumalar birlikte, yazma bariyer, sonraki okuma ayri
k = [cagri("a", "kod_listele", yol="."),
     cagri("b", "kod_ara", desen="x"),
     cagri("c", "kod_yaz", yol="a.txt", icerik="hi"),
     cagri("d", "kod_dosya_oku", yol="a.txt")]
assert [c["id"] for c in b._ilk_arac_grubu(k, "otomatik")] == ["a", "b"]
assert [c["id"] for c in b._ilk_arac_grubu(k[2:], "otomatik")] == ["c"]
# onayli modda da okumalar paralel, yazma onay bariyeri
assert [c["id"] for c in b._ilk_arac_grubu(k, "onayli")] == ["a", "b"]
# geri donusuz komut otomatikte bile bariyer
k2 = [cagri("a", "kod_listele", yol="."),
      cagri("b", "kod_calistir", komut="rm -rf x")]
assert [c["id"] for c in b._ilk_arac_grubu(k2, "otomatik")] == ["a"]
assert [c["id"] for c in b._ilk_arac_grubu(k2[1:], "otomatik")] == ["b"]
# bagimlilik isaretleri: web_incele/web_ara, birebir tekrar, onceki id
k3 = [cagri("a", "web_ara", query="x"), cagri("b", "web_incele", item={})]
assert [c["id"] for c in b._ilk_arac_grubu(k3, "otomatik")] == ["a"]
k4 = [cagri("a", "kod_listele", yol="."), cagri("b", "kod_listele", yol=".")]
assert [c["id"] for c in b._ilk_arac_grubu(k4, "otomatik")] == ["a"]
k5 = [cagri("onceki1", "kod_ara", desen="x"),
      cagri("b", "kod_dosya_oku", yol="onceki1")]
assert [c["id"] for c in b._ilk_arac_grubu(k5, "otomatik")] == ["onceki1"]

# 2. Gercek paralellik: 3 okuma ayni anda, sonuc mesajlari orijinal sirada
kilit = threading.Lock()
durum = {"aktif": 0, "en_cok": 0, "cagrilan": []}
def sahte_mcp(modul, tool, args, timeout=120):
    with kilit:
        durum["aktif"] += 1
        durum["en_cok"] = max(durum["en_cok"], durum["aktif"])
        durum["cagrilan"].append(tool)
    try:
        time.sleep(0.25)
        return {"ok": True, "tool": tool}
    finally:
        with kilit:
            durum["aktif"] -= 1

orig_mcp = b.mcp_call
b.mcp_call = sahte_mcp
try:
    o = oturum(kuyruk=[cagri("t1", "kod_listele", yol="."),
                       cagri("t2", "kod_ara", desen="x"),
                       cagri("t3", "skill_ara", query="y")])
    bas = time.time()
    r = b._kuyruk_isle(o)
    sure = time.time() - bas
    assert r is None and not o["kuyruk"], r
    assert durum["en_cok"] >= 3, durum
    assert sure < 0.6, sure  # sirali olsaydi >= 0.75
    arac_mesajlari = [m["tool_call_id"] for m in o["mesajlar"]
                      if m.get("role") == "tool"]
    assert arac_mesajlari == ["t1", "t2", "t3"], arac_mesajlari
    assert any(a["arac"] == "paralel" for a in o["adimlar"])

    # 3. Onay akisi korunur: okumalar paralel, yazmada durur, kalan kuyrukta
    durum["cagrilan"].clear()
    o = oturum(mod="onayli", kuyruk=[
        cagri("t1", "kod_listele", yol="."),
        cagri("t2", "kod_ara", desen="x"),
        cagri("t3", "kod_yaz", yol="a.txt", icerik="hi"),
        cagri("t4", "kod_dosya_oku", yol="a.txt")])
    r = b._kuyruk_isle(o, "plan")
    assert r and r["onay"] and o["durum"] == "onay_bekliyor", r
    assert "kod_yaz" not in durum["cagrilan"], durum
    assert [c["id"] for c in o["kuyruk"]] == ["t4"], o["kuyruk"]

    # 4. Tek arac hatasi grubu dusurmez, hata modele mesaj olarak gider
    def hatali_mcp(modul, tool, args, timeout=120):
        if tool == "kod_ara":
            raise ValueError("sahte hata")
        return {"ok": True}
    b.mcp_call = hatali_mcp
    o = oturum(kuyruk=[cagri("t1", "kod_listele", yol="."),
                       cagri("t2", "kod_ara", desen="x")])
    r = b._kuyruk_isle(o)
    assert r is None and not o["kuyruk"]
    icerikler = [m["content"] for m in o["mesajlar"] if m.get("role") == "tool"]
    assert any("sahte hata" in i for i in icerikler), icerikler
finally:
    b.mcp_call = orig_mcp

print("OK paralel/bagimli arac yurutme testleri")
