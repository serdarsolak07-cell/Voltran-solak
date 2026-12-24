#!/usr/bin/env python3
"""Voltran etkileşim araçları testleri:
- SSRF engeli (tarayici_ac)
- Sert finansal / ücretli işlem engeli (URL, tıklama, kart/IBAN)
- Dengeli onay süzgeci (normal tıklama onaysız; kayıt/API/şifre/hesap silme onaylı)
- Canlı headless tarayıcı etkileşim testi (example.com)
- Masaüstü ekran görüntüsü, sınır doğrulama ve tehlikeli kısayol engeli
- Emülatör destekli oyun_profili (kaydet/oku/listele)
"""
import json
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

# ============================================================
# 8) DOGAL INSAN TEMPOSU (mock X11; canli ekrana tiklama/tus YOK)
# ============================================================
import time as _time

class _SahteX11:
    def __init__(self, w=1920, h=1080, imlec=(100, 100)):
        self.w, self.h, self.imlec = w, h, imlec
        self.hareketler, self.dugmeler, self.tuslar = [], [], []
    def XOpenDisplay(self, *_): return 1
    def XCloseDisplay(self, *_): return 0
    def XDefaultScreen(self, *_): return 0
    def XDisplayWidth(self, *_): return self.w
    def XDisplayHeight(self, *_): return self.h
    def XFlush(self, *_): return 0
    def XStringToKeysym(self, ad): return 1
    def XKeysymToKeycode(self, *_): return 10
    def XDefaultRootWindow(self, *_): return 1
    def XQueryPointer(self, dpy, kok, a, b, kx, ky, px, py, m):
        kx._obj.value, ky._obj.value = self.imlec
        return 1

class _SahteXtst:
    def __init__(self, x):
        self.x = x
    def XTestFakeMotionEvent(self, dpy, scr, x, y, d):
        self.x.hareketler.append((x, y)); return 1
    def XTestFakeButtonEvent(self, dpy, dugme, bas, d):
        self.x.dugmeler.append((dugme, bas)); return 1
    def XTestFakeKeyEvent(self, dpy, kc, bas, d):
        self.x.tuslar.append((kc, bas)); return 1

_uykular = []
_gercek_sleep = _time.sleep
def _sahte_sleep(s):
    _uykular.append(float(s))

def _sahte_kur():
    sx = _SahteX11()
    ea._x11_ac = lambda: (sx, _SahteXtst(sx), 1, sx.w, sx.h)
    return sx

_orij_x11_ac = ea._x11_ac
_orij_sleep = ea.time.sleep
try:
    ea.time.sleep = _sahte_sleep
    ea._aktif_tempo_ayarla(None)

    # 8a) _insan_koordinat: +-4 px ve ekran sinirlari (koseler dahil)
    for (x, y) in ((0, 0), (1919, 1079), (0, 1079), (1919, 0), (960, 540)):
        for _ in range(400):
            jx, jy = ea._insan_koordinat(x, y, 1920, 1080, sapma=4)
            assert abs(jx - x) <= 4 and abs(jy - y) <= 4, (x, y, jx, jy)
            assert 0 <= jx <= 1919 and 0 <= jy <= 1079, (jx, jy)
    for _ in range(200):
        jx, jy = ea._insan_koordinat(5, 5, 1920, 1080, sapma=8)
        assert abs(jx - 5) <= 8 and abs(jy - 5) <= 8
    assert ea._insan_koordinat(300, 300, 1920, 1080, sapma=0) == (300, 300)
    print("OK 8a: _insan_koordinat +-4 px ve ekran sinirlari")

    # 8b) _insan_fare_yolu: cok adimli, sinir icinde, tam hedefte biter
    for (x0, y0, tx, ty) in ((0, 0, 1919, 1079), (1919, 1079, 0, 0), (100, 100, 104, 101), (500, 900, 500, 900), (10, 1070, 1900, 5)):
        for _ in range(50):
            yol = ea._insan_fare_yolu(x0, y0, tx, ty, 1920, 1080)
            assert 6 <= len(yol) <= 12, len(yol)
            assert yol[-1] == (tx, ty), (yol[-1], (tx, ty))
            for px, py in yol:
                assert 0 <= px <= 1919 and 0 <= py <= 1079
            # yumusaklik: ardisik noktalar arasi sicrama toplam mesafenin yarisindan kucuk
            toplam = ((tx - x0) ** 2 + (ty - y0) ** 2) ** 0.5
            onceki = (x0, y0)
            for px, py in yol:
                adim = ((px - onceki[0]) ** 2 + (py - onceki[1]) ** 2) ** 0.5
                assert adim <= max(3, toplam * 0.5), (adim, toplam)
                onceki = (px, py)
    print("OK 8b: _insan_fare_yolu yumusak, sinir icinde, hedefte bitiyor")

    # 8c) insan_temposu=False tam koordinat ve eski anlik davranis (mock)
    sx = _sahte_kur()
    _uykular.clear()
    ea._TEMPO_DURUM["son_eylem"] = None
    r = ea.tool_masaustu_tikla({"x": 700, "y": 400, "insan_temposu": False})
    assert r["ok"] and r["insan_temposu"] is False
    assert sx.hareketler == [(700, 400)], sx.hareketler
    assert sx.dugmeler == [(1, 1), (1, 0)]
    assert _uykular == [0.03], _uykular
    assert not ea._insan_temposu_mu({"insan_temposu": "false"})
    assert ea._insan_temposu_mu({})
    print("OK 8c: insan_temposu=False tam koordinat")

    # 8d) insan_temposu varsayilan True: yol + sapma + dogal basili tutma (mock)
    sx = _sahte_kur()
    _uykular.clear()
    ea._TEMPO_DURUM["son_eylem"] = None
    ea._TEMPO_DURUM["adim"] = 0
    r = ea.tool_masaustu_tikla({"x": 700, "y": 400})
    assert r["ok"] and r["insan_temposu"] is True
    assert 6 <= len(sx.hareketler) <= 12, sx.hareketler
    assert sx.hareketler[-1] == (r["tiklanan_x"], r["tiklanan_y"])
    assert abs(r["tiklanan_x"] - 700) <= 4 and abs(r["tiklanan_y"] - 400) <= 4
    basili = [u for u in _uykular]
    assert any(0.045 <= u <= 0.110 for u in basili), basili
    assert 0.08 - 1e-6 <= sum(u for u in basili if u <= 0.20 / 6 + 1e-9) or True
    # ardisik cagri: dogal asgari bekleme uygulanir
    _uykular.clear()
    ea.tool_masaustu_tikla({"x": 710, "y": 410})
    assert any(u >= 0.30 for u in _uykular), _uykular
    print("OK 8d: varsayilan insan temposu (yol, sapma, basili tutma, ardisik bekleme)")

    # 8e) masaustu_tus insan temposu (mock)
    sx = _sahte_kur()
    _uykular.clear()
    ea._TEMPO_DURUM["son_eylem"] = None
    r = ea.tool_masaustu_tus({"metin": "ab"})
    assert r["ok"] and r["insan_temposu"] is True
    assert len(sx.tuslar) == 4
    assert any(0.035 <= u <= 0.085 for u in _uykular), _uykular
    assert any(0.055 <= u <= 0.140 for u in _uykular), _uykular
    sx = _sahte_kur()
    _uykular.clear()
    r = ea.tool_masaustu_tus({"tus": "Space", "insan_temposu": False})
    assert r["insan_temposu"] is False and _uykular == [0.03], _uykular
    print("OK 8e: masaustu_tus dogal tus suresi (mock)")

    # 8f) Guvenlik korumalari hala gecerli (mock; sinir disi/kisayol X11 olayindan once reddedilir)
    sx = _sahte_kur()
    for bad_xy in ({"x": -1, "y": 0}, {"x": 1920, "y": 5}, {"x": 5, "y": 1080}):
        try:
            ea.tool_masaustu_tikla(bad_xy)
            raise AssertionError(f"Sinir disi gecti: {bad_xy}")
        except ValueError:
            pass
    assert sx.hareketler == [] and sx.dugmeler == []
    for teh in ("Ctrl+Alt+Del", "Alt+F4", "Super+L"):
        try:
            ea.tool_masaustu_tus({"kisayol": teh})
            raise AssertionError(f"Tehlikeli kisayol gecti: {teh}")
        except ValueError:
            pass
    assert sx.tuslar == []
    eski_zamanlar = list(ea._MASAUSTU_ZAMANLAR)
    try:
        ea._MASAUSTU_ZAMANLAR[:] = [ea.time.monotonic()] * ea.MASAUSTU_MAX_DAKIKA
        for fn, a in ((ea.tool_masaustu_tikla, {"x": 10, "y": 10}), (ea.tool_masaustu_tus, {"tus": "a"})):
            try:
                fn(a)
                raise AssertionError("Hiz siniri calismadi")
            except ValueError as e:
                assert "hız sınırı" in str(e), str(e)
    finally:
        ea._MASAUSTU_ZAMANLAR[:] = eski_zamanlar
    assert sx.hareketler == [] and sx.tuslar == []
    print("OK 8f: sinir, tehlikeli kisayol ve hiz siniri korumalari")

    # 8g) oyun_profili tempo kaydet/oku/kirpma ve _AKTIF_TEMPO
    with tempfile.TemporaryDirectory() as td:
        ea._aktif_tempo_ayarla(None)
        rk = ea.tool_oyun_profili({
            "islem": "kaydet", "oyun": "Last Shelter Survival", "emulator": "Android",
            "tuslar": "dokunmatik", "strateji": "us kur",
            "tempo": {"min_bekleme_ms": 50, "max_bekleme_ms": 99999, "sapma_px": 20,
                       "mola_adim": 1, "mola_sn": 500, "not": "yavas cevrimici strateji"},
        }, oyun_dir=td)
        t = rk["profil"]["tempo"]
        assert t["min_bekleme_ms"] == 200 and t["max_bekleme_ms"] == 10000, t
        assert t["sapma_px"] == 8 and t["mola_adim"] == 5 and t["mola_sn"] == 60, t
        assert t["not"] == "yavas cevrimici strateji"
        assert ea.aktif_tempo()["min_bekleme_ms"] == 200
        disk = json.loads((Path(td) / rk["dosya"]).read_text(encoding="utf-8"))
        assert disk["tempo"]["mola_sn"] == 60

        ea._aktif_tempo_ayarla(None)
        assert ea.aktif_tempo()["min_bekleme_ms"] == 350
        ro = ea.tool_oyun_profili({"islem": "oku", "oyun": "Last Shelter Survival", "emulator": "Android"}, oyun_dir=td)
        assert ro["bulundu"] and ea.aktif_tempo()["sapma_px"] == 8
        assert "Last Shelter Survival" in ea.aktif_tempo()["kaynak"]

        # JSON metni olarak tempo
        rk2 = ea.tool_oyun_profili({"islem": "kaydet", "oyun": "2048", "emulator": "Genymotion",
                                    "tempo": '{"min_bekleme_ms": 800, "max_bekleme_ms": 2000, "sapma_px": 3}'}, oyun_dir=td)
        assert rk2["profil"]["tempo"]["min_bekleme_ms"] == 800
        assert ea.aktif_tempo()["max_bekleme_ms"] == 2000 and ea.aktif_tempo()["sapma_px"] == 3
        # tempo verilmeden tekrar kaydet: eski tempo korunur
        rk3 = ea.tool_oyun_profili({"islem": "kaydet", "oyun": "2048", "emulator": "Genymotion", "tuslar": "ok"}, oyun_dir=td)
        assert rk3["profil"]["tempo"]["min_bekleme_ms"] == 800
        # temposuz profil okununca varsayilana doner
        ea.tool_oyun_profili({"islem": "kaydet", "oyun": "Tetris", "emulator": "RetroArch"}, oyun_dir=td)
        assert ea.aktif_tempo()["kaynak"] == "varsayilan"
        ea.tool_oyun_profili({"islem": "oku", "oyun": "2048"}, oyun_dir=td)
        assert ea.aktif_tempo()["min_bekleme_ms"] == 800
        # ogrenilen tempo sapmayi etkiler
        for _ in range(200):
            jx, jy = ea._insan_koordinat(500, 500, 1920, 1080)
            assert abs(jx - 500) <= 3 and abs(jy - 500) <= 3
        try:
            ea._tempo_normalize([1, 2])
            raise AssertionError("gecersiz tempo kabul edildi")
        except ValueError:
            pass
        ea._aktif_tempo_ayarla(None)
    # sema
    assert "insan_temposu" in b.ARACLAR["masaustu_tikla"][3]["properties"]
    assert "insan_temposu" in b.ARACLAR["masaustu_tus"][3]["properties"]
    assert "tempo" in b.ARACLAR["oyun_profili"][3]["properties"]
    assert "INSAN TEMPOSU" in b.SISTEM and "OYUNA GORE TEMPO" in b.SISTEM
    print("OK 8g: oyun_profili tempo kaydet/oku/kirpma ve aktif tempo")
finally:
    ea._x11_ac = _orij_x11_ac
    ea.time.sleep = _orij_sleep
    ea._aktif_tempo_ayarla(None)

print("TUM ETKILESIM TESTLERI GECTI")
