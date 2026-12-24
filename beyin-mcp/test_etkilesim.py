#!/usr/bin/env python3
"""Voltran etkileşim araçları testleri:
- SSRF engeli (tarayici_ac)
- Sert finansal / ücretli işlem engeli (URL, tıklama, kart/IBAN)
- Dengeli onay süzgeci (normal tıklama onaysız; kayıt/API/şifre/hesap silme onaylı)
- Canlı headless tarayıcı etkileşim testi (example.com)
- Masaüstü ekran görüntüsü, sınır doğrulama ve tehlikeli kısayol engeli
- Emülatör destekli oyun_profili (kaydet/oku/listele)
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beyin_mcp as b
import etkilesim_araclari as ea

# 1) Arac kaydi ve SISTEM kontrolu
for ad in (
    "tarayici_ac", "tarayici_ekran", "tarayici_tikla", "tarayici_yaz", "tarayici_kapat",
    "masaustu_ekran", "masaustu_tikla", "masaustu_tus", "oyun_profili",
):
    assert ad in b.ARACLAR, f"ARACLAR icinde yok: {ad}"

for parca in ("tarayici_ac", "masaustu_tikla", "oyun_profili", "SERT FINANSAL ENGEL", "EMULATOR TIPINI ASLA UNUTMA"):
    assert parca in b.SISTEM, f"SISTEM icinde yok: {parca}"
print("OK 1: ARACLAR ve SISTEM kayitlari")

# 2) SSRF engeli (tarayici_ac)
for kotu_url in (
    "http://127.0.0.1:3950",
    "http://localhost:8795",
    "https://s-ms-7c56-2.tailf11b38.ts.net:3950/",
    "file:///etc/passwd",
    "http://192.168.1.1/",
):
    try:
        ea.tool_tarayici_ac({"url": kotu_url})
        raise AssertionError(f"SSRF engellenmedi: {kotu_url}")
    except ValueError:
        pass
print("OK 2: SSRF engeli (5 ic ag / yerel adres)")

# 3) Sert finansal / ucretli islem engeli
for u in (
    "https://www.paypal.com/signin",
    "https://example.com/checkout",
    "https://example.com/store/buy-coins",
    "https://example.com/cart",
    "https://example.com/pricing",
    "https://stripe.com/payments",
):
    yasak, sebep = ea.finansal_yasak_mi("tarayici_ac", {"url": u})
    assert yasak, f"Finansal URL yakalanmadi: {u}"
    # Onay istememeli, arac_calistir aninda reddetmeli
    assert not b.onay_gerekir_mi("tarayici_ac", {"url": u}, "onayli")
    try:
        ea.tool_tarayici_ac({"url": u})
        raise AssertionError(f"Finansal URL acildi: {u}")
    except ValueError as e:
        assert "SERT ENGEL" in str(e), str(e)

for hedef in ("Satın Al", "Öde", "Buy Coins", "Add to Cart", "Subscribe", "Mağaza", "#checkout-btn"):
    yasak, _ = ea.finansal_yasak_mi("tarayici_tikla", {"hedef": hedef})
    assert yasak, f"Finansal tiklama yakalanmadi: {hedef}"
    assert not b.onay_gerekir_mi("tarayici_tikla", {"hedef": hedef}, "onayli")

for girdi in ("4532 1234 5678 9012", "TR330006100519786457841326"):
    yasak, _ = ea.finansal_yasak_mi("tarayici_yaz", {"hedef": "#q", "metin": girdi})
    assert yasak, f"Finansal girdi yakalanmadi: {girdi}"

yasak_alan, _ = ea.finansal_yasak_mi("tarayici_yaz", {"hedef": "input[name=credit_card]", "metin": "test"})
assert yasak_alan
print("OK 3: Sert finansal/ucretli islem engeli")

# 4) Dengeli onay suzgeci
# Normal islemler ONAYSIZ
assert not b.onay_gerekir_mi("tarayici_ac", {"url": "https://example.com"}, "onayli")
assert not b.onay_gerekir_mi("tarayici_ekran", {}, "onayli")
assert not b.onay_gerekir_mi("tarayici_kapat", {}, "onayli")
assert not b.onay_gerekir_mi("tarayici_tikla", {"hedef": "More information"}, "onayli")
assert not b.onay_gerekir_mi("tarayici_tikla", {"x": 200, "y": 300}, "onayli")
assert not b.onay_gerekir_mi("tarayici_tikla", {"kaydir": "asagi"}, "onayli")
assert not b.onay_gerekir_mi("tarayici_yaz", {"hedef": "#search", "metin": "Super Mario 64 RetroArch"}, "onayli")
assert not b.onay_gerekir_mi("masaustu_ekran", {}, "onayli")
assert not b.onay_gerekir_mi("masaustu_tikla", {"x": 500, "y": 500}, "onayli")
assert not b.onay_gerekir_mi("masaustu_tus", {"tus": "Space"}, "onayli")
assert not b.onay_gerekir_mi("oyun_profili", {"islem": "kaydet", "oyun": "Tetris", "emulator": "RetroArch"}, "onayli")

# Hassas finansal-disi islemler ONAYLI (onayli modda)
for hassas in ("Kayıt Ol", "Sign Up", "Register", "Create Key", "API Anahtarı Oluştur", "Gönder", "Submit"):
    assert b.onay_gerekir_mi("tarayici_tikla", {"hedef": hassas}, "onayli"), f"Onay istemedi: {hassas}"
assert b.onay_gerekir_mi("tarayici_yaz", {"hedef": "input[type=password]", "metin": "x"}, "onayli")
assert b.onay_gerekir_mi("tarayici_yaz", {"hedef": "#sifre", "metin": "x"}, "onayli")

# Hesap silme tam otomatik modda bile ONAYLI
for silme in ("Hesabı Sil", "Delete Account", "Kalıcı Sil"):
    assert b.geri_donusuz_mu("tarayici_tikla", {"hedef": silme}), f"Geri donusuz degil: {silme}"
    assert b.onay_gerekir_mi("tarayici_tikla", {"hedef": silme}, "otomatik"), f"Otomatikte sormadi: {silme}"
print("OK 4: Dengeli onay suzgeci")

# 5) Canli headless tarayici testi (example.com)
try:
    r_ac = ea.tool_tarayici_ac({"url": "https://example.com", "bekle_ms": 500})
    assert r_ac["ok"] and "Example Domain" in r_ac["baslik"], r_ac
    assert r_ac["oge_sayisi"] >= 1, r_ac
    assert "<<<DIS_WEB_VERISI_BASLANGIC" in r_ac["icerik"]

    r_ekran = ea.tool_tarayici_ekran({})
    assert r_ekran["ok"] and os.path.exists(r_ekran["dosya"])
    assert os.path.getsize(r_ekran["dosya"]) > 1000
    os.remove(r_ekran["dosya"])

    r_kaydir = ea.tool_tarayici_tikla({"kaydir": "asagi"})
    assert r_kaydir["ok"] and r_kaydir["islem"] == "kaydir:asagi"

    r_tik = ea.tool_tarayici_tikla({"hedef": "a"})
    assert r_tik["ok"] and "iana.org" in r_tik["url"], r_tik
finally:
    r_kap = ea.tool_tarayici_kapat({})
    assert r_kap["ok"]
print("OK 5: Canli headless tarayici (ac -> ekran -> kaydir -> tikla -> kapat)")

# 6) Masaustu ekran goruntusu + sinir kontrolu + tehlikeli kisayol engeli (aktif pencereye tiklamaz)
r_me = ea.tool_masaustu_ekran({})
assert r_me["ok"] and r_me["genislik"] > 0 and r_me["yukseklik"] > 0
assert os.path.exists(r_me["dosya"]) and os.path.getsize(r_me["dosya"]) > 2000
os.remove(r_me["dosya"])

for bad_xy in ({"x": -10, "y": 10}, {"x": 99999, "y": 10}):
    try:
        ea.tool_masaustu_tikla(bad_xy)
        raise AssertionError(f"Sinir disi koordinat gecildi: {bad_xy}")
    except ValueError:
        pass

for teh in ("Ctrl+Alt+Del", "Ctrl+Alt+Backspace", "Super+L", "Alt+F4", "Ctrl+Alt+F1", "Ctrl+Alt+L"):
    try:
        ea.tool_masaustu_tus({"kisayol": teh})
        raise AssertionError(f"Tehlikeli kisayol gecildi: {teh}")
    except ValueError as e:
        assert "engellendi" in str(e).lower(), str(e)

try:
    ea.tool_masaustu_tus({"metin": "4532 1234 5678 9012"})
    raise AssertionError("Kart no masaustu_tus icinde gecildi")
except ValueError as e:
    assert "SERT ENGEL" in str(e)
print(f"OK 6: Masaustu X11 ekran ({r_me['genislik']}x{r_me['yukseklik']}), sinir ve kisayol guvenligi")

# 7) Oyun ogrenme profili (oyun_profili)
with tempfile.TemporaryDirectory() as td:
    r_yok = ea.tool_oyun_profili({"islem": "oku", "oyun": "Super Mario 64", "emulator": "RetroArch"}, oyun_dir=td)
    assert r_yok["ok"] and not r_yok["bulundu"]
    assert "RetroArch" in r_yok["mesaj"] and "web_ara" in r_yok["mesaj"]

    # Emulator olmadan kaydet reddedilmeli
    try:
        ea.tool_oyun_profili({"islem": "kaydet", "oyun": "Super Mario 64"}, oyun_dir=td)
        raise AssertionError("Emulator olmadan kaydet gecti")
    except ValueError as e:
        assert "emulator" in str(e).lower()

    r_kay = ea.tool_oyun_profili({
        "islem": "kaydet",
        "oyun": "Super Mario 64",
        "emulator": "RetroArch",
        "tuslar": "Yon tuslari: hareket, Z: zipla, X: yumruk",
        "strateji": "Once Bob-omb Battlefield yildizlarini topla",
        "notlar": "Mupen64Plus-Next cekirdegi",
    }, oyun_dir=td)
    assert r_kay["ok"] and r_kay["dosya"] == "super-mario-64__retroarch.json"

    r_oku = ea.tool_oyun_profili({"islem": "oku", "oyun": "Super Mario 64", "emulator": "RetroArch"}, oyun_dir=td)
    assert r_oku["ok"] and r_oku["bulundu"] and r_oku["profil"]["emulator"] == "RetroArch"

    r_oku_genel = ea.tool_oyun_profili({"islem": "oku", "oyun": "Super Mario 64"}, oyun_dir=td)
    assert r_oku_genel["ok"] and r_oku_genel["bulundu"] and len(r_oku_genel["profiller"]) == 1

    r_lst = ea.tool_oyun_profili({"islem": "listele"}, oyun_dir=td)
    assert r_lst["ok"] and r_lst["toplam"] == 1 and r_lst["profiller"][0]["emulator"] == "RetroArch"
print("OK 7: oyun_profili (oku/kaydet/listele + emulator zorunlulugu)")

print("TUM ETKILESIM TESTLERI GECTI")
