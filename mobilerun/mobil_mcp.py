#!/media/s/PROJELER/Voltran/mobilerun/.venv/bin/python
# -*- coding: utf-8 -*-
"""mobil-mcp: Mobilerun tabanli telefon kontrol MCP modulu (Voltran Solak).

Mobilerun (droidrun/mobilerun, MIT) kutuphanesinin Android ADB surucusunu
(mobilerun_core_local.driver.android.adb.AndroidDriver, portal_mode="disabled")
kullanir; telefona Portal APK kurulumu GEREKMEZ. Goruntu adb screencap,
arayuz agaci uiautomator, dokunma/kaydirma adb input ile yapilir.

Voltran JSON-RPC MCP kalibi (talimat-mcp 3939 gibi):
  MCP:    http://127.0.0.1:3940/mcp
  Saglik: http://127.0.0.1:3940/saglik

Guvenlik:
- Sert finansal engel: odeme/magaza/banka/satin alma uygulamalari acilmaz;
  ekranda odeme/satin alma penceresi gorunuyorsa dokunma/kaydirma/yazi engellenir
  (yalnizca geri/ana ekran tusuna izin verilir).
- Dogal insan temposu (insan_temposu, varsayilan acik): kucuk koordinat sapmasi,
  eylemler arasi rastgele bekleme, belirli adimda mola.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import random
import re
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KOK = Path(__file__).resolve().parent
PORT = int(os.environ.get("MOBIL_MCP_PORT", "3940"))
ADB = os.environ.get("ADBUTILS_ADB_PATH") or "/home/s/Oyunlar/scrcpy/adb"
os.environ["ADBUTILS_ADB_PATH"] = ADB
VARSAYILAN_SERI = os.environ.get("MOBIL_MCP_SERI", "tgbm9hpnlvayylvo")
EKRAN_DIR = Path("/tmp/voltran-ekran")
LOG = KOK / ".run" / "eylemler.log"

# ---------------------------------------------------------------- finansal engel
# beyin-mcp/etkilesim_araclari.py ile ayni sert kural (kopya; beyin dosyasina bagimli degil)
FINANSAL_METIN_RE = re.compile(
    r"(?i)(\b|_)(öde|ode|ödeme|odeme|satın\s*al|satin\s*al|sepete\s*ekle|"
    r"sipariş\s*ver|siparis\s*ver|siparişi\s*onayla|siparisi\s*onayla|"
    r"abone\s*ol|ücretli|ucretli|bakiye\s*yükle|bakiye\s*yukle|"
    r"para\s*yükle|para\s*yukle|para\s*transfer|havale|eft|"
    r"kredi\s*kart[ıi]?|banka\s*kart[ıi]?|kart\s*numara|cvv|cvc|iban|"
    r"elmas\s*al|altın\s*al|altin\s*al|coin\s*al|jeton\s*al|mağaza|magaza|"
    r"pay\s*now|buy\s*now|purchase|checkout|place\s*order|confirm\s*order|"
    r"add\s*to\s*cart|subscribe|top[\s-]*up|credit\s*card|debit\s*card|"
    r"card\s*number|billing|paypal|stripe|wire\s*transfer|in[\s-]*app\s*purchase|"
    r"microtransaction|buy\s+(coins|gems|gold|diamonds|credits|pack|bundle)|"
    r"google\s*play\s*(ödeme|odeme|payment|billing)|shop|store)(\b|_)"
)
KART_NO_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
FINANSAL_PAKET_RE = re.compile(
    r"(?i)(^com\.android\.vending$|\.vending$|wallet|paypal|bank|banque|banka|"
    r"revolut|wise\.android|binance|coinbase|paribu|btcturk|papara|ininal|"
    r"stripe|klarna|\bpay\b|payment)"
)
FINANSAL_AKTIVITE_RE = re.compile(
    r"(?i)(billing|purchase|checkout|payment|vending|wallet|finsky.*billing)"
)


def finansal_metin_yasak_mi(metin):
    s = str(metin or "").strip()
    if not s:
        return False, ""
    m = FINANSAL_METIN_RE.search(s)
    if m:
        return True, f"ucretli/odeme/magaza ifadesi ({m.group(2)})"
    return False, ""


def finansal_girdi_yasak_mi(metin):
    s = str(metin or "")
    if IBAN_RE.search(s.replace(" ", "").upper()):
        return True, "IBAN girisi engellendi"
    for m in KART_NO_RE.finditer(s):
        if 13 <= len(re.sub(r"\D", "", m.group(0))) <= 19:
            return True, "kart numarasi benzeri giris engellendi"
    return False, ""


def finansal_paket_yasak_mi(paket):
    p = str(paket or "")
    if p and FINANSAL_PAKET_RE.search(p):
        return True, f"odeme/magaza/banka uygulamasi ({p})"
    return False, ""


# ---------------------------------------------------------------- insan temposu
_TEMPO = {"min_bekleme_ms": 250, "max_bekleme_ms": 750, "sapma_px": 3,
          "mola_adim": 30, "mola_sn": 3}
_TEMPO_DURUM = {"son_eylem": 0.0, "adim": 0}
_KILIT = threading.Lock()


def _hizli_mi(args):
    v = (args or {}).get("hizli", False)
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip().lower() in ("true", "1", "evet", "yes", "on", "hizli")
    return bool(v)


def _insan_mi(args):
    v = (args or {}).get("insan_temposu", True)
    if v is None:
        return True
    if isinstance(v, str):
        return v.strip().lower() not in ("false", "0", "hayir", "hayır", "no", "off", "")
    return bool(v)


def _sapma(x, y, w, h):
    s = _TEMPO["sapma_px"]
    def d():
        return max(-s, min(s, int(round(random.gauss(0, s / 2.0)))))
    return (max(0, min(w - 1, int(x) + d())), max(0, min(h - 1, int(y) + d())))


def _tempo_bekle():
    """Onceki eylemden bu yana dogal bekleme; her mola_adim eylemde kisa mola."""
    simdi = time.monotonic()
    gecen = simdi - _TEMPO_DURUM["son_eylem"] if _TEMPO_DURUM["son_eylem"] else 1e9
    hedef = random.uniform(_TEMPO["min_bekleme_ms"], _TEMPO["max_bekleme_ms"]) / 1000.0
    bekle = max(0.0, hedef - gecen)
    _TEMPO_DURUM["adim"] += 1
    mola = 0.0
    if _TEMPO_DURUM["adim"] % _TEMPO["mola_adim"] == 0:
        mola = _TEMPO["mola_sn"] * random.uniform(0.8, 1.2)
    toplam = bekle + mola
    if toplam > 0:
        time.sleep(toplam)
    return round(toplam, 2)


def _eylem_bitti():
    _TEMPO_DURUM["son_eylem"] = time.monotonic()


def _logla(kayit):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        kayit = dict(kayit, zaman=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    except Exception:
        pass


# ---------------------------------------------------------------- cihaz
_DONGU = asyncio.new_event_loop()
_SURUCULER = {}


def _calistir(coro, timeout=90):
    return asyncio.run_coroutine_threadsafe(coro, _DONGU).result(timeout)


def _dongu_baslat():
    t = threading.Thread(target=_DONGU.run_forever, daemon=True)
    t.start()


async def _adb_devices():
    proc = await asyncio.create_subprocess_exec(
        ADB, "devices", "-l", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, _ = await proc.communicate()
    cihazlar = []
    for satir in out.decode("utf-8", "replace").splitlines()[1:]:
        p = satir.split()
        if len(p) >= 2:
            bilgi = dict(x.split(":", 1) for x in p[2:] if ":" in x)
            cihazlar.append({"seri": p[0], "durum": p[1], "model": bilgi.get("model", "")})
    return cihazlar


async def _surucu(seri):
    from mobilerun_core_local.driver.android.adb import AndroidDriver
    acik_seri = bool(seri)
    seri = seri or VARSAYILAN_SERI
    cihazlar = await _adb_devices()
    eslesen = [c for c in cihazlar if c["seri"] == seri]
    if not eslesen:
        eslesen = [c for c in cihazlar if seri in c["seri"] and c["durum"] == "device"]
    if not eslesen and not acik_seri:
        hazir = [c for c in cihazlar if c["durum"] == "device"]
        if len(hazir) == 1:
            eslesen = hazir
    if not eslesen:
        raise RuntimeError(f"Telefon bagli degil: {seri}. Bagli cihazlar: {[c['seri'] for c in cihazlar]}")
    seri = eslesen[0]["seri"]
    if eslesen[0]["durum"] != "device":
        raise RuntimeError(f"Telefon hazir degil ({eslesen[0]['durum']}): {seri}")
    d = _SURUCULER.get(seri)
    if d is None:
        d = AndroidDriver(serial=seri, portal_mode="disabled")
        _SURUCULER[seri] = d
    try:
        await d.ensure_connected()
    except Exception:
        _SURUCULER.pop(seri, None)
        d = AndroidDriver(serial=seri, portal_mode="disabled")
        await d.connect()
        _SURUCULER[seri] = d
    return d


async def _on_plan(d):
    """Ondeki uygulama paketi ve aktivitesi (salt-okunur dumpsys)."""
    paket, aktivite = "", ""
    try:
        out = await d.device.shell("dumpsys window")
        m = re.search(r"mCurrentFocus=Window\{[^}]*\s([\w\.]+)/([\w\.\$/]+)", out or "")
        if not m:
            m = re.search(r"mFocusedApp=.*?(?:ActivityRecord\{\S+ \S+ )?([\w\.]+)/([\w\.\$/]+)", out or "")
        if m:
            paket, aktivite = m.group(1), m.group(2)
    except Exception:
        pass
    return paket, aktivite


def _dugumleri_gez(node, liste):
    if not isinstance(node, dict):
        return
    liste.append(node)
    for c in node.get("children") or []:
        _dugumleri_gez(c, liste)


async def _ui(d):
    try:
        ui = await d.get_ui_tree()
    except Exception as e:
        return None, [], f"arayuz agaci okunamadi: {e}"
    dugumler = []
    _dugumleri_gez(ui.get("a11y_tree") or {}, dugumler)
    return ui, dugumler, ""


def _ekran_finansal_mi(paket, aktivite, dugumler):
    for kontrol, deger in ((finansal_paket_yasak_mi, paket),):
        y, s = kontrol(deger)
        if y:
            return True, s
    if aktivite and FINANSAL_AKTIVITE_RE.search(aktivite):
        return True, f"odeme ekrani ({aktivite})"
    for n in dugumler:
        for alan in ("text", "contentDescription", "hint"):
            y, s = finansal_metin_yasak_mi(n.get(alan))
            if y:
                return True, f"ekranda {s}: '{str(n.get(alan))[:60]}'"
        y, s = finansal_paket_yasak_mi(n.get("packageName"))
        if y:
            return True, s
    return False, ""


def _nokta_finansal_mi(x, y, dugumler):
    for n in dugumler:
        b = n.get("boundsInScreen") or {}
        try:
            icinde = b["left"] <= x <= b["right"] and b["top"] <= y <= b["bottom"]
        except Exception:
            icinde = False
        if not icinde:
            continue
        for alan in ("text", "contentDescription", "hint", "resourceId"):
            y_, s = finansal_metin_yasak_mi(n.get(alan))
            if y_:
                return True, f"dokunulan oge {s}"
    return False, ""


def _boyut(png):
    try:
        from PIL import Image
        with Image.open(io.BytesIO(png)) as im:
            return im.size
    except Exception:
        return (1080, 2460)


def _kucult(png, max_kenar=1280):
    from PIL import Image
    with Image.open(io.BytesIO(png)) as im:
        im = im.convert("RGB")
        oran = min(1.0, max_kenar / max(im.size))
        if oran < 1.0:
            im = im.resize((int(im.size[0] * oran), int(im.size[1] * oran)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        return buf.getvalue(), im.size, oran


def _tam_sayi(args, ad, zorunlu=True):
    v = (args or {}).get(ad)
    if v is None or v == "":
        if zorunlu:
            raise ValueError(f"{ad} gerekli")
        return None
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        raise ValueError(f"{ad} sayi olmali")


# ---------------------------------------------------------------- araclar
async def t_durum(args):
    cihazlar = await _adb_devices()
    seri = args.get("seri") or VARSAYILAN_SERI
    sonuc = {"ok": True, "adb": ADB, "cihazlar": cihazlar, "hedef_seri": seri,
             "portal_apk_gerekli": False, "surucu": "mobilerun AndroidDriver (portal_mode=disabled, dogrudan ADB)"}
    try:
        import importlib.metadata as md
        sonuc["mobilerun_surum"] = md.version("mobilerun")
    except Exception:
        pass
    try:
        d = await _surucu(seri)
        paket, aktivite = await _on_plan(d)
        ui, dugumler, hata = await _ui(d)
        if not paket and ui:
            paket = (ui.get("phone_state") or {}).get("packageName", "")
        try:
            ws = await d.device.window_size()
            sonuc["ekran"] = {"genislik": ws.width, "yukseklik": ws.height}
        except Exception:
            pass
        try:
            sonuc["model"] = await d.device.getprop("ro.product.model")
            sonuc["android"] = await d.device.getprop("ro.build.version.release")
        except Exception:
            pass
        sonuc["ondeki_uygulama"] = paket
        sonuc["ondeki_aktivite"] = aktivite
        y, s = _ekran_finansal_mi(paket, aktivite, dugumler)
        sonuc["finansal_ekran"] = y
        if y:
            sonuc["finansal_sebep"] = s
        sonuc["bagli"] = True
    except Exception as e:
        sonuc["bagli"] = False
        sonuc["hata"] = str(e)
        sonuc["ok"] = False
    return sonuc, None


async def t_ekran(args):
    t0 = time.monotonic()
    hizli = _hizli_mi(args)
    d = await _surucu(args.get("seri"))
    png = await d.screenshot()
    w, h = _boyut(png)
    EKRAN_DIR.mkdir(parents=True, exist_ok=True)
    yol = EKRAN_DIR / f"telefon-{datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    yol.write_bytes(png)
    # eski telefon goruntulerini buda (son 30)
    eskiler = sorted(EKRAN_DIR.glob("telefon-*.png"))
    for p in eskiler[:-30]:
        try:
            p.unlink()
        except Exception:
            pass
    paket, aktivite = await _on_plan(d)
    if hizli:
        # Hizli mod: yavas uiautomator arayuz agaci dokumu ATLANIR; yalnizca
        # adb screencap + ondeki uygulama (paket/aktivite) alinir. Paket ve
        # aktivite duzeyindeki finansal/magaza/banka kontrolu aynen calisir.
        ui, dugumler, hata = None, [], ""
    else:
        ui, dugumler, hata = await _ui(d)
    if not paket and ui:
        paket = (ui.get("phone_state") or {}).get("packageName", "")
    ogeler = []
    for n in dugumler:
        etiket = (n.get("text") or n.get("contentDescription") or "").strip()
        if not etiket and not n.get("clickable"):
            continue
        b = n.get("boundsInScreen") or {}
        if not b:
            continue
        ogeler.append({"metin": etiket[:80], "id": n.get("resourceId", ""),
                       "tiklanabilir": bool(n.get("clickable")),
                       "merkez": [(b.get("left", 0) + b.get("right", 0)) // 2,
                                  (b.get("top", 0) + b.get("bottom", 0)) // 2]})
    y, s = _ekran_finansal_mi(paket, aktivite, dugumler)
    sonuc = {"ok": True, "dosya_yolu": str(yol), "genislik": w, "yukseklik": h,
             "ondeki_uygulama": paket, "finansal_ekran": y,
             "ogeler": [] if hizli else ogeler[:60],
             "not": "Koordinatlar telefon pikselidir (genislik x yukseklik). Goruntuyu gormek icin ekrani_incele aracina dosya_yolu verilebilir."}
    if hizli:
        sonuc["hizli"] = True
        sonuc["not"] += " Hizli mod: arayuz agaci okunmadi (ogeler bos); finansal kontrol paket/aktivite duzeyinde yapildi."
    if y:
        sonuc["finansal_sebep"] = s
    if hata:
        sonuc["uyari"] = hata
    resim = None
    if args.get("resim_ekle", True) not in (False, "false", "0"):
        try:
            jpg, boyut, oran = _kucult(png)
            resim = {"data": base64.b64encode(jpg).decode(), "mimeType": "image/jpeg"}
            sonuc["resim_boyutu"] = list(boyut)
            sonuc["resim_olcek"] = round(oran, 4)
            if oran < 1.0:
                sonuc["not"] += " Ekli kucuk resimdeki koordinati resim_olcek degerine bolerek telefon koordinatina cevir."
        except Exception as e:
            sonuc["resim_hatasi"] = str(e)
    sonuc["sure_ms"] = int(round((time.monotonic() - t0) * 1000))
    return sonuc, resim


async def _eylem_oncesi_kontrol(d, args, etiket_alanlari=("etiket",)):
    for alan in etiket_alanlari:
        y, s = finansal_metin_yasak_mi(args.get(alan))
        if y:
            raise PermissionError(f"SERT ENGEL (finansal/ucretli islem): {s}")
    paket, aktivite = await _on_plan(d)
    ui, dugumler, _ = await _ui(d)
    if not paket and ui:
        paket = (ui.get("phone_state") or {}).get("packageName", "")
    y, s = _ekran_finansal_mi(paket, aktivite, dugumler)
    if y:
        raise PermissionError(f"SERT ENGEL (finansal/ucretli islem): {s}. Yalnizca telefon_tus geri/ana_ekran kullanilabilir.")
    return paket, dugumler


async def t_dokun(args):
    x, y = _tam_sayi(args, "x"), _tam_sayi(args, "y")
    d = await _surucu(args.get("seri"))
    paket, dugumler = await _eylem_oncesi_kontrol(d, args)
    yy, s = _nokta_finansal_mi(x, y, dugumler)
    if yy:
        raise PermissionError(f"SERT ENGEL (finansal/ucretli islem): {s}")
    png = None
    try:
        ws = await d.device.window_size()
        w, h = ws.width, ws.height
    except Exception:
        w, h = 1080, 2460
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError(f"koordinat ekran disinda ({w}x{h})")
    insan = _insan_mi(args)
    bekle = _tempo_bekle() if insan else 0.0
    hx, hy = _sapma(x, y, w, h) if insan else (x, y)
    await d.tap(hx, hy)
    _eylem_bitti()
    _logla({"arac": "telefon_dokun", "istenen": [x, y], "yapilan": [hx, hy], "bekleme": bekle, "uygulama": paket})
    return {"ok": True, "yapilan": "dokun", "istenen": [x, y], "dokunulan": [hx, hy],
            "bekleme_sn": bekle, "insan_temposu": insan, "uygulama": paket}, None


async def t_kaydir(args):
    d = await _surucu(args.get("seri"))
    try:
        ws = await d.device.window_size()
        w, h = ws.width, ws.height
    except Exception:
        w, h = 1080, 2460
    yon = str(args.get("yon") or "").strip().lower()
    if all(args.get(k) is not None for k in ("x1", "y1", "x2", "y2")):
        x1, y1, x2, y2 = (_tam_sayi(args, k) for k in ("x1", "y1", "x2", "y2"))
    elif yon:
        cx, cy = w // 2, h // 2
        dx, dy = int(w * 0.3), int(h * 0.25)
        harita = {"yukari": (cx, cy + dy, cx, cy - dy), "asagi": (cx, cy - dy, cx, cy + dy),
                  "sola": (cx + dx, cy, cx - dx, cy), "saga": (cx - dx, cy, cx + dx, cy),
                  "up": (cx, cy + dy, cx, cy - dy), "down": (cx, cy - dy, cx, cy + dy),
                  "left": (cx + dx, cy, cx - dx, cy), "right": (cx - dx, cy, cx + dx, cy)}
        if yon not in harita:
            raise ValueError("yon: yukari|asagi|sola|saga")
        x1, y1, x2, y2 = harita[yon]
    else:
        raise ValueError("yon veya x1,y1,x2,y2 gerekli")
    for (px, py) in ((x1, y1), (x2, y2)):
        if not (0 <= px < w and 0 <= py < h):
            raise ValueError(f"koordinat ekran disinda ({w}x{h})")
    paket, _ = await _eylem_oncesi_kontrol(d, args)
    sure = _tam_sayi(args, "sure_ms", zorunlu=False) or 600
    sure = max(150, min(3000, sure))
    insan = _insan_mi(args)
    bekle = _tempo_bekle() if insan else 0.0
    if insan:
        x1, y1 = _sapma(x1, y1, w, h)
        x2, y2 = _sapma(x2, y2, w, h)
        sure = int(sure * random.uniform(0.85, 1.2))
    await d.swipe(x1, y1, x2, y2, float(sure))
    _eylem_bitti()
    _logla({"arac": "telefon_kaydir", "yapilan": [x1, y1, x2, y2], "sure_ms": sure, "bekleme": bekle, "uygulama": paket})
    return {"ok": True, "yapilan": "kaydir", "baslangic": [x1, y1], "bitis": [x2, y2],
            "sure_ms": sure, "bekleme_sn": bekle, "insan_temposu": insan, "uygulama": paket}, None


TUSLAR = {"geri": 4, "back": 4, "ana_ekran": 3, "anaekran": 3, "home": 3, "enter": 66,
          "son_uygulamalar": 187, "recent": 187}


async def t_tus(args):
    tus = str(args.get("tus") or "").strip().lower()
    if tus not in TUSLAR:
        raise ValueError("tus: geri | ana_ekran | enter | son_uygulamalar")
    d = await _surucu(args.get("seri"))
    if tus == "enter":
        await _eylem_oncesi_kontrol(d, args)
    insan = _insan_mi(args)
    bekle = _tempo_bekle() if insan else 0.0
    await d.press_key_code(TUSLAR[tus])
    _eylem_bitti()
    _logla({"arac": "telefon_tus", "tus": tus, "bekleme": bekle})
    return {"ok": True, "yapilan": "tus", "tus": tus, "bekleme_sn": bekle, "insan_temposu": insan}, None


async def t_yazi(args):
    metin = str(args.get("metin") or "")
    if not metin:
        raise ValueError("metin gerekli")
    if len(metin) > 500:
        raise ValueError("metin en fazla 500 karakter")
    y, s = finansal_girdi_yasak_mi(metin)
    if y:
        raise PermissionError(f"SERT ENGEL (finansal/ucretli islem): {s}")
    d = await _surucu(args.get("seri"))
    paket, _ = await _eylem_oncesi_kontrol(d, args)
    insan = _insan_mi(args)
    bekle = _tempo_bekle() if insan else 0.0
    ok = await d.input_text(metin, bool(args.get("temizle", False)))
    _eylem_bitti()
    _logla({"arac": "telefon_yazi", "uzunluk": len(metin), "uygulama": paket})
    return {"ok": bool(ok), "yapilan": "yazi", "uzunluk": len(metin), "bekleme_sn": bekle,
            "insan_temposu": insan, "uygulama": paket}, None


PAKET_RE = re.compile(r"^[A-Za-z][\w]*(\.[\w]+)+$")


async def t_uygulama(args):
    islem = str(args.get("islem") or "liste").strip().lower()
    d = await _surucu(args.get("seri"))
    if islem == "liste":
        paketler = await d.list_packages(include_system=bool(args.get("sistem", False)))
        paketler = sorted(paketler)
        ara = str(args.get("ara") or "").lower()
        if ara:
            paketler = [p for p in paketler if ara in p.lower()]
        return {"ok": True, "sayi": len(paketler), "paketler": paketler[:300]}, None
    paket = str(args.get("paket") or "").strip()
    if not PAKET_RE.match(paket):
        raise ValueError("gecerli paket adi gerekli (orn. com.more.lastshelter.gp)")
    if islem in ("ac", "baslat", "start"):
        y, s = finansal_paket_yasak_mi(paket)
        if y:
            raise PermissionError(f"SERT ENGEL (finansal/ucretli islem): {s}")
        insan = _insan_mi(args)
        bekle = _tempo_bekle() if insan else 0.0
        msg = await d.start_app(paket)
        _eylem_bitti()
        _logla({"arac": "telefon_uygulama", "islem": "ac", "paket": paket})
        return {"ok": True, "yapilan": "ac", "paket": paket, "mesaj": msg, "bekleme_sn": bekle}, None
    if islem in ("kapat", "durdur", "stop"):
        await d.stop_app(paket)
        _logla({"arac": "telefon_uygulama", "islem": "kapat", "paket": paket})
        return {"ok": True, "yapilan": "kapat", "paket": paket}, None
    raise ValueError("islem: liste | ac | kapat")


ARAC_ISLEVLERI = {
    "telefon_durum": t_durum,
    "telefon_ekran": t_ekran,
    "telefon_dokun": t_dokun,
    "telefon_kaydir": t_kaydir,
    "telefon_tus": t_tus,
    "telefon_yazi": t_yazi,
    "telefon_uygulama": t_uygulama,
}
EYLEM_ARACLARI = {"telefon_dokun", "telefon_kaydir", "telefon_tus", "telefon_yazi", "telefon_uygulama"}

SERI = {"type": "string", "description": "Cihaz seri no (varsayilan Redmi 13 tgbm9hpnlvayylvo)"}
INSAN = {"type": "boolean", "description": "Dogal insan temposu (varsayilan true)"}
ETIKET = {"type": "string", "description": "Dokunulan ogenin bilinen adi/yazisi (odeme/satin alma ise engellenir)"}
ARACLAR = [
    {"name": "telefon_durum", "description": "Telefon durumu (salt-okunur): bagli cihazlar, model, ekran boyutu, ondeki uygulama, finansal ekran mi.",
     "inputSchema": {"type": "object", "properties": {"seri": SERI}}},
    {"name": "telefon_ekran", "description": "Telefon ekran goruntusu alir (salt-okunur). PNG /tmp/voltran-ekran/telefon-*.png olarak kaydedilir, kucultulmus JPEG goruntu ve arayuz ogeleri (metin + merkez koordinat) doner. hizli=true ile arayuz agaci atlanir (daha hizli).",
     "inputSchema": {"type": "object", "properties": {"seri": SERI, "resim_ekle": {"type": "boolean"}, "hizli": {"type": "boolean", "description": "true ise yavas uiautomator arayuz agaci atlanir, yalnizca ekran goruntusu + ondeki uygulama alinir (oyunlar icin hizli; ogeler bos doner, paket duzeyi finansal kontrol aktif kalir). Varsayilan false"}}}},
    {"name": "telefon_dokun", "description": "Telefon ekraninda (x,y) telefon pikseline dokunur. Dogal insan temposu ve sert finansal engel uygulanir.",
     "inputSchema": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}, "etiket": ETIKET, "insan_temposu": INSAN, "seri": SERI}, "required": ["x", "y"]}},
    {"name": "telefon_kaydir", "description": "Telefon ekranini kaydirir: yon (yukari|asagi|sola|saga) veya x1,y1,x2,y2. Insan temposu + finansal engel.",
     "inputSchema": {"type": "object", "properties": {"yon": {"type": "string"}, "x1": {"type": "integer"}, "y1": {"type": "integer"}, "x2": {"type": "integer"}, "y2": {"type": "integer"}, "sure_ms": {"type": "integer"}, "etiket": ETIKET, "insan_temposu": INSAN, "seri": SERI}}},
    {"name": "telefon_tus", "description": "Sistem tusu: geri | ana_ekran | enter | son_uygulamalar. Finansal ekranda yalnizca geri/ana_ekran calisir.",
     "inputSchema": {"type": "object", "properties": {"tus": {"type": "string"}, "insan_temposu": INSAN, "seri": SERI}, "required": ["tus"]}},
    {"name": "telefon_yazi", "description": "Odakli alana metin yazar (kart no/IBAN ve odeme ekranlari engelli).",
     "inputSchema": {"type": "object", "properties": {"metin": {"type": "string"}, "temizle": {"type": "boolean"}, "insan_temposu": INSAN, "seri": SERI}, "required": ["metin"]}},
    {"name": "telefon_uygulama", "description": "Uygulama listele (islem=liste, ara=...), ac (islem=ac, paket=...) veya kapat (islem=kapat). Magaza/odeme/banka uygulamalari acilmaz.",
     "inputSchema": {"type": "object", "properties": {"islem": {"type": "string"}, "paket": {"type": "string"}, "ara": {"type": "string"}, "sistem": {"type": "boolean"}, "insan_temposu": INSAN, "seri": SERI}}},
]


def arac_calistir(ad, args):
    if ad not in ARAC_ISLEVLERI:
        raise ValueError(f"bilinmeyen arac: {ad}")
    args = dict(args or {})
    if ad in EYLEM_ARACLARI:
        with _KILIT:
            return _calistir(ARAC_ISLEVLERI[ad](args))
    return _calistir(ARAC_ISLEVLERI[ad](args))


def rpc_iste(req):
    yontem = req.get("method", "")
    rid = req.get("id")
    if yontem == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
            "serverInfo": {"name": "mobil-mcp", "version": "1.0.0"}}}
    if yontem in ("notifications/initialized", "ping"):
        return {"jsonrpc": "2.0", "id": rid, "result": {}} if rid is not None else None
    if yontem == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": ARACLAR}}
    if yontem == "tools/call":
        p = req.get("params", {}) or {}
        try:
            sonuc, resim = arac_calistir(p.get("name", ""), p.get("arguments", {}))
            icerik = [{"type": "text", "text": json.dumps(sonuc, ensure_ascii=False)}]
            if resim:
                icerik.append({"type": "image", "data": resim["data"], "mimeType": resim["mimeType"]})
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": icerik, "structuredContent": sonuc, "isError": False}}
        except Exception as e:
            hata = {"ok": False, "hata": str(e)}
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(hata, ensure_ascii=False)}],
                "structuredContent": hata, "isError": True}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Bilinmeyen yontem: {yontem}"}}


class Isleyici(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gonder(self, kod, govde, tip="application/json; charset=utf-8"):
        b = govde.encode("utf-8") if isinstance(govde, str) else govde
        self.send_response(kod)
        self.send_header("Content-Type", tip)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/saglik", "/health", "/api/health"):
            try:
                cihazlar = _calistir(_adb_devices(), timeout=10)
            except Exception:
                cihazlar = []
            hedef = [c for c in cihazlar if (c["seri"] == VARSAYILAN_SERI or VARSAYILAN_SERI in c["seri"]) and c["durum"] == "device"]
            if not hedef:
                hedef = [c for c in cihazlar if c["durum"] == "device"] if len([c for c in cihazlar if c["durum"] == "device"]) == 1 else []
            self._gonder(200, json.dumps({"ok": True, "servis": "mobil-mcp", "port": PORT,
                                          "telefon_bagli": bool(hedef), "cihazlar": cihazlar,
                                          "portal_apk_gerekli": False}, ensure_ascii=False))
        elif self.path == "/":
            self._gonder(200, json.dumps({"servis": "mobil-mcp", "mcp": f"http://127.0.0.1:{PORT}/mcp"}, ensure_ascii=False))
        else:
            self._gonder(404, json.dumps({"hata": "bulunamadi"}))

    def do_POST(self):
        if self.path.split("?")[0] != "/mcp":
            self._gonder(404, json.dumps({"hata": "bulunamadi"}))
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
        except Exception as e:
            self._gonder(400, json.dumps({"hata": str(e)}))
            return
        cevaplar = []
        for r in (req if isinstance(req, list) else [req]):
            c = rpc_iste(r)
            if c is not None:
                cevaplar.append(c)
        if not cevaplar:
            self._gonder(202, "")
            return
        self._gonder(200, json.dumps(cevaplar if isinstance(req, list) else cevaplar[0], ensure_ascii=False))


def stdio():
    for satir in sys.stdin:
        satir = satir.strip()
        if not satir:
            continue
        c = rpc_iste(json.loads(satir))
        if c is not None:
            print(json.dumps(c, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    _dongu_baslat()
    if "--stdio" in sys.argv:
        stdio()
    else:
        if "--port" in sys.argv:
            PORT = int(sys.argv[sys.argv.index("--port") + 1])
        print(f"mobil-mcp: http://127.0.0.1:{PORT}/  MCP: http://127.0.0.1:{PORT}/mcp", flush=True)
        ThreadingHTTPServer(("127.0.0.1", PORT), Isleyici).serve_forever()
