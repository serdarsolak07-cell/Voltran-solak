#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mobil-mcp (Mobilerun) testleri. Telefon uzerinde dokunma/kaydirma YAPMAZ.
- MCP protokolu: initialize, tools/list, saglik
- Sert finansal engel ve dogal insan temposu (sahte surucu ile)
- Canli salt-okunur: Redmi 13 bagli mi, telefon_durum, telefon_ekran
Calistirma: python3 test_mobil_mcp.py
"""
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
URL = "http://127.0.0.1:3940"
gecti = 0
kaldi = 0


def kontrol(ad, kosul, detay=""):
    global gecti, kaldi
    if kosul:
        gecti += 1
        print(f"  OK   {ad}")
    else:
        kaldi += 1
        print(f"  HATA {ad} {detay}")


def rpc(method, params=None, rid=1):
    req = urllib.request.Request(URL + "/mcp", data=json.dumps(
        {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def cagir(ad, args=None):
    d = rpc("tools/call", {"name": ad, "arguments": args or {}})
    res = d["result"]
    return json.loads(res["content"][0]["text"]), res


print("1) MCP protokolu")
d = rpc("initialize")
kontrol("initialize", d["result"]["serverInfo"]["name"] == "mobil-mcp")
d = rpc("tools/list")
adlar = [t["name"] for t in d["result"]["tools"]]
for a in ("telefon_durum", "telefon_ekran", "telefon_dokun", "telefon_kaydir", "telefon_tus", "telefon_uygulama"):
    kontrol(f"arac var: {a}", a in adlar, adlar)
with urllib.request.urlopen(URL + "/saglik", timeout=10) as r:
    s = json.loads(r.read().decode())
kontrol("saglik ok", s.get("ok") is True, s)
kontrol("saglik portal APK gerekmez", s.get("portal_apk_gerekli") is False)

print("2) Finansal engel + insan temposu (sahte surucu, telefona dokunmaz)")
spec = importlib.util.spec_from_file_location("mobil_mcp", KOK / "mobil_mcp.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SahteCihaz:
    def __init__(self):
        self.olaylar = []

    async def window_size(self):
        class W:
            width, height = 1080, 2460
        return W()


class SahteSurucu:
    def __init__(self, dugumler=None, paket="com.more.lastshelter.gp"):
        self.device = SahteCihaz()
        self.dugumler = dugumler or []
        self.paket = paket
        self.taplar = []
        self.kaydirmalar = []
        self.tuslar = []
        self.acilan = []

    async def tap(self, x, y):
        self.taplar.append((x, y))

    async def swipe(self, x1, y1, x2, y2, sure):
        self.kaydirmalar.append((x1, y1, x2, y2, sure))

    async def press_key_code(self, k):
        self.tuslar.append(k)

    async def start_app(self, p):
        self.acilan.append(p)
        return "ok"

    async def input_text(self, t, clear=False):
        return True


def sahte_kur(s):
    async def _s(seri):
        return s
    async def _on(d):
        return d.paket, ""
    async def _ui(d):
        return {"a11y_tree": {"children": d.dugumler}}, d.dugumler, ""
    m._surucu = _s
    m._on_plan = _on
    m._ui = _ui
    m._TEMPO_DURUM.update(son_eylem=0.0, adim=0)


def calistir(coro):
    import asyncio
    return asyncio.run(coro)


s = SahteSurucu()
sahte_kur(s)
try:
    calistir(m.t_dokun({"x": 100, "y": 200, "etiket": "Satın Al"}))
    kontrol("etiket 'Satın Al' dokunmasi engellenir", False)
except PermissionError:
    kontrol("etiket 'Satın Al' dokunmasi engellenir", len(s.taplar) == 0)

s = SahteSurucu(paket="com.android.vending")
sahte_kur(s)
try:
    calistir(m.t_dokun({"x": 100, "y": 200, "insan_temposu": False}))
    kontrol("Play Store ondeyken dokunma engellenir", False)
except PermissionError:
    kontrol("Play Store ondeyken dokunma engellenir", len(s.taplar) == 0)
r = calistir(m.t_tus({"tus": "geri", "insan_temposu": False}))
kontrol("finansal ekranda geri tusu serbest", s.tuslar == [4])

s = SahteSurucu(dugumler=[{"text": "Buy Now", "boundsInScreen": {"left": 0, "top": 0, "right": 1080, "bottom": 2460},
                           "children": []}])
sahte_kur(s)
try:
    calistir(m.t_kaydir({"yon": "yukari", "insan_temposu": False}))
    kontrol("ekranda 'Buy Now' varken kaydirma engellenir", False)
except PermissionError:
    kontrol("ekranda 'Buy Now' varken kaydirma engellenir", len(s.kaydirmalar) == 0)

s = SahteSurucu()
sahte_kur(s)
try:
    calistir(m.t_uygulama({"islem": "ac", "paket": "com.android.vending"}))
    kontrol("Play Store acma engellenir", False)
except PermissionError:
    kontrol("Play Store acma engellenir", s.acilan == [])
try:
    calistir(m.t_yazi({"metin": "4111 1111 1111 1111"}))
    kontrol("kart numarasi yazma engellenir", False)
except PermissionError:
    kontrol("kart numarasi yazma engellenir", True)

s = SahteSurucu()
sahte_kur(s)
r, _ = calistir(m.t_dokun({"x": 500, "y": 1000, "insan_temposu": False}))
kontrol("normal dokunma yapilir (tempo kapali, tam koordinat)", s.taplar == [(500, 1000)], s.taplar)
s = SahteSurucu()
sahte_kur(s)
t0 = time.monotonic()
r1, _ = calistir(m.t_dokun({"x": 500, "y": 1000}))
r2, _ = calistir(m.t_dokun({"x": 500, "y": 1000}))
sure = time.monotonic() - t0
kontrol("insan temposu varsayilan acik", r1["insan_temposu"] is True)
kontrol("ardisik dokunusta dogal bekleme var", r2["bekleme_sn"] >= 0.2, r2)
kontrol("sapma sinirli (<=3 px)", all(abs(a - 500) <= 3 and abs(b - 1000) <= 3 for a, b in s.taplar), s.taplar)
try:
    calistir(m.t_dokun({"x": 5000, "y": 10, "insan_temposu": False}))
    kontrol("ekran disi koordinat reddedilir", False)
except ValueError:
    kontrol("ekran disi koordinat reddedilir", True)
try:
    calistir(m.t_tus({"tus": "guc", "insan_temposu": False}))
    kontrol("izinsiz tus reddedilir", False)
except ValueError:
    kontrol("izinsiz tus reddedilir", True)


print("2b) Hizli ekran modu (sahte surucu, arayuz agaci atlanmali)")
import base64 as _b64
_PNG = _b64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


class SahteEkranSurucu(SahteSurucu):
    def __init__(self, paket="com.more.lastshelter.gp"):
        super().__init__(paket=paket)
        self.goruntu = 0

    async def screenshot(self):
        self.goruntu += 1
        return _PNG


def hizli_kur(s):
    sahte_kur(s)
    sayac = {"ui": 0}
    async def _ui(d):
        sayac["ui"] += 1
        return {"a11y_tree": {"children": d.dugumler}}, d.dugumler, ""
    m._ui = _ui
    return sayac


kontrol("hizli parametresi semada (varsayilan yok/false)",
        any(t["name"] == "telefon_ekran" and t["inputSchema"]["properties"].get("hizli", {}).get("type") == "boolean"
            and "hizli" not in t["inputSchema"].get("required", []) for t in m.ARACLAR))
kontrol("_TEMPO sikilastirildi", m._TEMPO == {"min_bekleme_ms": 250, "max_bekleme_ms": 750, "sapma_px": 3,
                                              "mola_adim": 30, "mola_sn": 3}, m._TEMPO)

s = SahteEkranSurucu()
sayac = hizli_kur(s)
r, _ = calistir(m.t_ekran({"hizli": True, "resim_ekle": False}))
kontrol("hizli=True arayuz agaci dokumunu atlar", sayac["ui"] == 0, sayac)
kontrol("hizli=True ekran goruntusu alir", s.goruntu == 1 and Path(r.get("dosya_yolu", "/yok")).is_file(), r.get("dosya_yolu"))
kontrol("hizli=True boyut doner", isinstance(r.get("genislik"), int) and isinstance(r.get("yukseklik"), int), r)
kontrol("hizli=True ondeki uygulama doner", r.get("ondeki_uygulama") == "com.more.lastshelter.gp", r.get("ondeki_uygulama"))
kontrol("hizli=True finansal_ekran bayragi doner", r.get("finansal_ekran") is False, r.get("finansal_ekran"))
kontrol("hizli=True ogeler bos ve hizli=True", r.get("ogeler") == [] and r.get("hizli") is True, r)
kontrol("hizli=True sure_ms doner", isinstance(r.get("sure_ms"), int) and r["sure_ms"] >= 0, r.get("sure_ms"))

s = SahteEkranSurucu(paket="com.android.vending")
sayac = hizli_kur(s)
r, _ = calistir(m.t_ekran({"hizli": "true", "resim_ekle": False}))
kontrol("hizli modda Play Store paketi finansal_ekran=True", sayac["ui"] == 0 and r.get("finansal_ekran") is True, r)

s = SahteEkranSurucu()
sayac = hizli_kur(s)
r, _ = calistir(m.t_ekran({"resim_ekle": False}))
kontrol("varsayilan (hizli yok) arayuz agacini okur", sayac["ui"] == 1 and "hizli" not in r, (sayac, r.get("hizli")))

print("3) Canli salt-okunur (Redmi 13)")
kontrol("saglik: telefon bagli", s is not None and json.loads(urllib.request.urlopen(URL + "/saglik", timeout=10).read()).get("telefon_bagli") is True)
sonuc, _ = cagir("telefon_durum")
kontrol("telefon_durum ok", sonuc.get("ok") is True and sonuc.get("bagli") is True, sonuc)
kontrol("Redmi 13 listede", any("tgbm9hpnlvayylvo" in c["seri"] for c in sonuc.get("cihazlar", [])), sonuc.get("cihazlar"))
sonuc, res = cagir("telefon_ekran")
kontrol("telefon_ekran ok", sonuc.get("ok") is True, sonuc)
yol = Path(sonuc.get("dosya_yolu", "/yok"))
kontrol("ekran goruntusu kaydedildi", yol.is_file() and yol.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", yol)
kontrol("goruntu MCP image olarak dondu", any(c.get("type") == "image" for c in res["content"]))
print(f"  ekran: {yol} {sonuc.get('genislik')}x{sonuc.get('yukseklik')} ondeki={sonuc.get('ondeki_uygulama')}")

print(f"\nSONUC: {gecti} gecti, {kaldi} kaldi")
sys.exit(1 if kaldi else 0)
