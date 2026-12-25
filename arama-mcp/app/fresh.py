from __future__ import annotations

"""Taze veri kaynaklari (anahtar gerektirmez, ucretsiz):
- hava  : Open-Meteo (geocoding + tahmin) -> hava durumu sorgulari
- haber : Google News RSS + SearXNG haber kategorisi (time_range=day/week) -> haber sorgulari
- fiyat : Yahoo Finance canli (doviz, altin/gumus, BIST/hisse/endeks), CoinGecko (kripto),
          Frankfurter/ECB (doviz), SearXNG taze web, Google News + SearXNG haber -> fiyat/piyasa sorgulari
Dis istekler app.ssrf.safe_get ile yapilir (SSRF korumasi + yonlendirme kontrolu).
Yalnizca yerel SearXNG (sabit, yapilandirilmis adres) dogrudan cagrilir.
"""

import asyncio
import html
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote_plus, urlencode

import httpx

from app.ssrf import safe_get

UA = "Mozilla/5.0 (Voltran arama-mcp; personal research)"
TIMEOUT = float(os.environ.get("ARAMA_FRESH_TIMEOUT", "10"))

_TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")


def fold(text: str) -> str:
    return (text or "").translate(_TR_MAP).lower()


WEATHER_RE = re.compile(
    r"\b(hava durumu|hava nasil|havalar|weather|forecast|sicaklik|kac derece|yagmur yag|kar yag|meteoroloji|tahmin hava)\b"
)
NEWS_RE = re.compile(
    r"\b(haber|haberleri|haberler|news|son dakika|gundem|gelisme|gelismeler|headlines|latest)\b"
)
PRICE_RE = re.compile(
    r"\b(fiyat|fiyati|fiyatlari|price|kac tl|kac lira|kac dolar|kac euro|kur|kuru|doviz|borsa|bist|bist100|"
    r"bitcoin|btc|ethereum|eth|altin|gram altin|ceyrek altin|ons|gumus|dolar|euro|sterlin|coin|"
    r"hisse|hissesi|hisseleri|endeks|endeksi|nasdaq|s&p|sp500|xu100|piyasa|piyasalari|stock|stocks|share)\b"
)


def classify(text: str) -> str | None:
    t = fold(text)
    if WEATHER_RE.search(t):
        return "hava"
    if NEWS_RE.search(t):
        return "haber"
    if PRICE_RE.search(t):
        return "fiyat"
    if market_kind(text) in {"stock", "metal", "forex"} and re.search(
        r"\b(bugun|nasil|ne durumda|kac|today|hisse|hissesi)\b", t
    ) or re.fullmatch(r"\s*[A-Z]{3,6}(\.IS)?\s*", text or ""):
        return "fiyat"
    return None


# ---------------------------------------------------------------- yardimcilar
async def _json(url: str) -> Any:
    resp = await safe_get(url, timeout=TIMEOUT, headers={"User-Agent": UA, "Accept": "application/json"})
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}")
    return resp.json()


async def _text(url: str) -> str:
    resp = await safe_get(url, timeout=TIMEOUT, headers={"User-Agent": UA})
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}")
    return resp.text


def _fmt_num(x: Any, digits: int = 1) -> str:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    s = f"{v:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- hava
WMO_TR = {
    0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağılı sis",
    51: "hafif çisenti", 53: "çisenti", 55: "yoğun çisenti", 56: "donan çisenti", 57: "yoğun donan çisenti",
    61: "hafif yağmur", 63: "yağmur", 65: "kuvvetli yağmur", 66: "donan yağmur", 67: "kuvvetli donan yağmur",
    71: "hafif kar", 73: "kar", 75: "yoğun kar", 77: "kar taneleri", 80: "hafif sağanak", 81: "sağanak",
    82: "kuvvetli sağanak", 85: "hafif kar sağanağı", 86: "kuvvetli kar sağanağı", 95: "gök gürültülü fırtına",
    96: "dolulu fırtına", 99: "kuvvetli dolulu fırtına",
}

_WEATHER_STOP = {
    "hava", "durumu", "durum", "nasil", "havalar", "weather", "forecast", "sicaklik", "kac", "derece",
    "bugun", "yarin", "simdi", "su", "an", "today", "tomorrow", "now", "in", "icin", "the", "ne",
    "olacak", "nedir", "haftalik", "saatlik", "gunluk", "tahmini", "tahmin", "lutfen", "soyle",
    "bana", "ver", "bak", "misin", "mi", "current", "report", "ve", "ile", "daki", "deki",
}
_SUFFIX_RE = re.compile(r"(?:'|’)?(?:daki|deki|taki|teki|da|de|ta|te|nin|nun|in|un|dan|den|tan|ten|daki)$")


def weather_place(text: str) -> str:
    words = re.findall(r"[\w'’-]+", text or "")
    out: list[str] = []
    for w in words:
        base = w
        fw = fold(w)
        if fw in _WEATHER_STOP:
            continue
        # "Lyon'da" -> "Lyon"
        m = re.match(r"^(.+?)(?:'|’)(\w+)$", w)
        if m:
            base = m.group(1)
        else:
            m2 = re.match(r"^(\w{4,}?)(da|de|ta|te)$", w, flags=re.I)
            if m2 and fold(m2.group(1)) not in _WEATHER_STOP:
                base = m2.group(1)
        if fold(base) in _WEATHER_STOP or not base:
            continue
        out.append(base)
    return " ".join(out[:4]).strip()


async def weather(text: str) -> list[dict[str, Any]]:
    place = weather_place(text)
    if not place:
        return []
    geo = await _json(
        "https://geocoding-api.open-meteo.com/v1/search?"
        + urlencode({"name": place, "count": 1, "language": "tr", "format": "json"})
    )
    hits = (geo or {}).get("results") or []
    if not hits:
        return []
    g = hits[0]
    params = {
        "latitude": g["latitude"], "longitude": g["longitude"],
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
        "timezone": "auto", "forecast_days": 3,
    }
    fc = await _json("https://api.open-meteo.com/v1/forecast?" + urlencode(params))
    cur = fc.get("current") or {}
    day = fc.get("daily") or {}
    name = ", ".join(x for x in (g.get("name"), g.get("admin1") if g.get("admin1") != g.get("name") else None, g.get("country")) if x)
    cond = WMO_TR.get(int(cur.get("weather_code") or 0), "")
    parts = [
        f"Ölçüm zamanı {str(cur.get('time') or '').replace('T', ' ')} ({fc.get('timezone')}).",
        f"Şu an {_fmt_num(cur.get('temperature_2m'))} °C (hissedilen {_fmt_num(cur.get('apparent_temperature'))} °C)"
        + (f", {cond}" if cond else "")
        + f", nem %{cur.get('relative_humidity_2m')}, rüzgâr {_fmt_num(cur.get('wind_speed_10m'))} km/s.",
    ]
    labels = ["Bugün", "Yarın", "Öbür gün"]
    for i, d in enumerate((day.get("time") or [])[:3]):
        try:
            dc = WMO_TR.get(int(day["weather_code"][i]), "")
            parts.append(
                f"{labels[i]} ({d}): en yüksek {_fmt_num(day['temperature_2m_max'][i])} °C, "
                f"en düşük {_fmt_num(day['temperature_2m_min'][i])} °C, yağış ihtimali "
                f"%{day['precipitation_probability_max'][i]}" + (f", {dc}" if dc else "") + "."
            )
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    url = (
        "https://open-meteo.com/en/docs#"
        + urlencode({"latitude": g["latitude"], "longitude": g["longitude"]})
    )
    return [{
        "id": f"openmeteo:{g.get('id')}",
        "title": f"{name} güncel hava durumu (Open-Meteo)",
        "url": url,
        "summary": " ".join(parts),
        "source": "openmeteo",
        "source_label": "Hava",
        "kind": "weather",
        "fresh": True,
        "published": str(cur.get("time") or ""),
        "downloadable": False,
    }]


# ---------------------------------------------------------------- haber
def _news_query(text: str) -> str:
    q = re.sub(r"\b(haberleri|haberler|haber|news|son dakika)\b", " ", text or "", flags=re.I)
    q = re.sub(r"\s+", " ", q).strip(" ?!.,")
    return q or (text or "").strip()


def _lang(text: str) -> str:
    from app.answer import detect_lang

    try:
        return detect_lang(text)
    except Exception:
        return "tr"


async def google_news(text: str, limit: int = 8) -> list[dict[str, Any]]:
    q = _news_query(text)
    if _lang(text) == "tr":
        loc = {"hl": "tr", "gl": "TR", "ceid": "TR:tr"}
    else:
        loc = {"hl": "en-US", "gl": "US", "ceid": "US:en"}
    xml = await _text("https://news.google.com/rss/search?" + urlencode({"q": q + " when:3d", **loc}))
    root = ET.fromstring(xml)
    out: list[dict[str, Any]] = []
    for it in root.iter("item"):
        title = html.unescape((it.findtext("title") or "")).strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        pub = (it.findtext("pubDate") or "").strip()
        try:
            dt = parsedate_to_datetime(pub).astimezone(timezone.utc)
            pub_iso = dt.strftime("%Y-%m-%d %H:%M UTC")
            ts = dt.timestamp()
        except Exception:
            pub_iso, ts = pub, 0.0
        src_el = it.find("source")
        publisher = (src_el.text or "").strip() if src_el is not None else ""
        desc = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(it.findtext("description") or "")))
        desc = re.sub(r"\s+", " ", desc).strip()
        out.append({
            "id": link, "title": title[:200], "url": link,
            "summary": (f"Yayın: {pub_iso}. " if pub_iso else "") + (f"Kaynak: {publisher}. " if publisher else "") + desc[:240],
            "source": "gnews", "source_label": "Haber",
            "kind": "news", "fresh": True, "published": pub_iso, "_ts": ts,
            "downloadable": False,
        })
    out.sort(key=lambda x: -float(x.get("_ts") or 0))
    return out[:limit]


async def searx_news(text: str, limit: int = 8, time_range: str = "day") -> list[dict[str, Any]]:
    base = os.environ.get("ARAMA_SEARXNG_URL", "http://127.0.0.1:18080").rstrip("/")
    q = _news_query(text)
    lang = "tr-TR" if _lang(text) == "tr" else "en-US"
    data: dict[str, Any] = {}
    for tr in ([time_range, "week"] if time_range == "day" else [time_range]):
        params = {"q": q, "format": "json", "categories": "news", "language": lang}
        if tr:
            params["time_range"] = tr
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": UA}) as client:
                resp = await client.get(f"{base}/search", params=params)
                if resp.status_code == 200:
                    data = resp.json()
        except Exception:
            data = {}
        if data.get("results"):
            break
    out = []
    for r in data.get("results") or []:
        url = str(r.get("url") or "").strip()
        title = html.unescape(str(r.get("title") or "")).strip()
        if not url or not title:
            continue
        pub = str(r.get("publishedDate") or "")[:16].replace("T", " ")
        out.append({
            "id": url, "title": title[:200], "url": url,
            "summary": (f"Yayın: {pub}. " if pub else "")
            + html.unescape(re.sub(r"<[^>]+>", "", str(r.get("content") or "")))[:280],
            "source": "searxng_news", "source_label": "Haber",
            "kind": "news", "fresh": True, "published": pub, "downloadable": False,
        })
        if len(out) >= limit:
            break
    return out


async def news(text: str) -> list[dict[str, Any]]:
    results = await asyncio.gather(google_news(text), searx_news(text), return_exceptions=True)
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    lists = [r for r in results if isinstance(r, list)]
    # kaynaklari sirayla harmanla
    for i in range(max((len(x) for x in lists), default=0)):
        for lst in lists:
            if i < len(lst):
                key = fold(lst[i]["title"])[:80]
                if key not in seen:
                    seen.add(key)
                    merged.append(lst[i])
    if not merged and all(isinstance(r, Exception) for r in results):
        raise RuntimeError("haber kaynaklarina ulasilamadi")
    return merged[:12]


# ---------------------------------------------------------------- fiyat
COINS = {
    "bitcoin": "bitcoin", "btc": "bitcoin", "ethereum": "ethereum", "eth": "ethereum",
    "solana": "solana", "sol": "solana", "dogecoin": "dogecoin", "doge": "dogecoin",
    "xrp": "ripple", "ripple": "ripple", "cardano": "cardano", "bnb": "binancecoin",
    "litecoin": "litecoin", "tron": "tron", "avalanche": "avalanche-2",
}
FIAT = {
    "dolar": "USD", "usd": "USD", "dollar": "USD", "euro": "EUR", "eur": "EUR",
    "sterlin": "GBP", "gbp": "GBP", "frank": "CHF", "chf": "CHF", "yen": "JPY",
    "lira": "TRY", "tl": "TRY", "try": "TRY",
}


async def crypto_price(coin_id: str) -> dict[str, Any]:
    d = await _json(
        "https://api.coingecko.com/api/v3/simple/price?"
        + urlencode({"ids": coin_id, "vs_currencies": "usd,eur,try", "include_24hr_change": "true",
                     "include_last_updated_at": "true"})
    )
    c = (d or {}).get(coin_id) or {}
    if not c:
        raise RuntimeError("CoinGecko bos yanit")
    ts = c.get("last_updated_at")
    when = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ts else ""
    ch = c.get("usd_24h_change")
    summary = (
        (f"Güncelleme: {when}. " if when else "")
        + f"1 {coin_id} = {_fmt_num(c.get('usd'), 2)} USD = {_fmt_num(c.get('eur'), 2)} EUR = {_fmt_num(c.get('try'), 2)} TRY."
        + (f" Son 24 saatte değişim: %{_fmt_num(ch, 2)}." if ch is not None else "")
    )
    return {
        "id": f"coingecko:{coin_id}", "title": f"{coin_id.capitalize()} güncel fiyatı (CoinGecko)",
        "url": f"https://www.coingecko.com/en/coins/{coin_id}", "summary": summary,
        "source": "fiyat", "source_label": "Fiyat", "kind": "price", "fresh": True,
        "published": when, "downloadable": False,
    }


async def fiat_rates(bases: list[str]) -> list[dict[str, Any]]:
    out = []
    for base in bases:
        targets = [t for t in ("TRY", "EUR", "USD") if t != base]
        d = await _json(
            "https://api.frankfurter.dev/v1/latest?" + urlencode({"base": base, "symbols": ",".join(targets)})
        )
        rates = (d or {}).get("rates") or {}
        if not rates:
            continue
        summary = f"ECB referans kuru, tarih {d.get('date')}: " + ", ".join(
            f"1 {base} = {_fmt_num(v, 4)} {k}" for k, v in rates.items()
        ) + "."
        out.append({
            "id": f"frankfurter:{base}", "title": f"{base} güncel döviz kuru (Frankfurter / ECB)",
            "url": f"https://frankfurter.dev/", "summary": summary,
            "source": "fiyat", "source_label": "Fiyat", "kind": "price", "fresh": True,
            "published": str(d.get("date") or ""), "downloadable": False,
        })
    return out


async def searx_fresh_web(text: str, limit: int = 6) -> list[dict[str, Any]]:
    base = os.environ.get("ARAMA_SEARXNG_URL", "http://127.0.0.1:18080").rstrip("/")
    out: list[dict[str, Any]] = []
    for tr in ("week", "month"):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": UA}) as client:
                resp = await client.get(f"{base}/search", params={"q": text, "format": "json", "time_range": tr})
                data = resp.json() if resp.status_code == 200 else {}
        except Exception:
            data = {}
        for r in data.get("results") or []:
            url = str(r.get("url") or "").strip()
            title = html.unescape(str(r.get("title") or "")).strip()
            if url and title:
                out.append({
                    "id": url, "title": title[:200], "url": url,
                    "summary": html.unescape(re.sub(r"<[^>]+>", "", str(r.get("content") or "")))[:300],
                    "source": "fiyat_web", "source_label": "Fiyat-web",
                    "kind": "price", "fresh": True, "downloadable": False,
                })
            if len(out) >= limit:
                break
        if out:
            break
    return out


# ---------------------------------------------------------------- Yahoo Finance (canli/yari canli fiyat)
# Anahtar gerektirmez: query1.finance.yahoo.com/v8/finance/chart/<sembol>. SSRF korumali safe_get ile.
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36"
)
TROY_OUNCE_G = 31.1034768

# sembol -> (Turkce ad, tur)
YAHOO_SYMBOLS: dict[str, tuple[str, str]] = {
    "GC=F": ("Altın vadeli (ons)", "metal"),
    "SI=F": ("Gümüş vadeli (ons)", "metal"),
    "USDTRY=X": ("Dolar/TL", "forex"),
    "EURTRY=X": ("Euro/TL", "forex"),
    "EURUSD=X": ("Euro/Dolar", "forex"),
    "GBPTRY=X": ("Sterlin/TL", "forex"),
    "GBPUSD=X": ("Sterlin/Dolar", "forex"),
    "CHFTRY=X": ("İsviçre Frangı/TL", "forex"),
    "JPYTRY=X": ("Japon Yeni/TL", "forex"),
    "XU100.IS": ("BIST 100 endeksi", "index"),
    "XU030.IS": ("BIST 30 endeksi", "index"),
    "^GSPC": ("S&P 500 endeksi", "index"),
    "^IXIC": ("Nasdaq Composite endeksi", "index"),
    "^DJI": ("Dow Jones endeksi", "index"),
    "^GDAXI": ("DAX endeksi", "index"),
    "NVDA": ("NVIDIA hissesi", "stock"),
    "AAPL": ("Apple hissesi", "stock"),
    "TSLA": ("Tesla hissesi", "stock"),
    "MSFT": ("Microsoft hissesi", "stock"),
    "AMZN": ("Amazon hissesi", "stock"),
    "GOOGL": ("Alphabet (Google) hissesi", "stock"),
    "META": ("Meta hissesi", "stock"),
    "THYAO.IS": ("Türk Hava Yolları hissesi", "stock"),
    "ASELS.IS": ("Aselsan hissesi", "stock"),
    "GARAN.IS": ("Garanti BBVA hissesi", "stock"),
    "AKBNK.IS": ("Akbank hissesi", "stock"),
    "ISCTR.IS": ("İş Bankası (C) hissesi", "stock"),
    "YKBNK.IS": ("Yapı Kredi hissesi", "stock"),
    "KCHOL.IS": ("Koç Holding hissesi", "stock"),
    "EREGL.IS": ("Erdemir hissesi", "stock"),
    "BIMAS.IS": ("BİM hissesi", "stock"),
    "TUPRS.IS": ("Tüpraş hissesi", "stock"),
    "SISE.IS": ("Şişecam hissesi", "stock"),
    "SASA.IS": ("Sasa hissesi", "stock"),
}
_NAME_TO_TICKER = {
    "nvidia": "NVDA", "apple": "AAPL", "tesla": "TSLA", "microsoft": "MSFT", "amazon": "AMZN",
    "google": "GOOGL", "alphabet": "GOOGL", "meta": "META", "facebook": "META",
    "thy": "THYAO.IS", "thyao": "THYAO.IS", "turk hava yollari": "THYAO.IS",
    "aselsan": "ASELS.IS", "asels": "ASELS.IS", "garanti": "GARAN.IS", "garan": "GARAN.IS",
    "akbank": "AKBNK.IS", "akbnk": "AKBNK.IS", "is bankasi": "ISCTR.IS", "isctr": "ISCTR.IS",
    "yapi kredi": "YKBNK.IS", "ykbnk": "YKBNK.IS", "koc holding": "KCHOL.IS", "kchol": "KCHOL.IS",
    "erdemir": "EREGL.IS", "eregl": "EREGL.IS", "bim": "BIMAS.IS", "bimas": "BIMAS.IS",
    "tupras": "TUPRS.IS", "tuprs": "TUPRS.IS", "sisecam": "SISE.IS", "sise": "SISE.IS",
    "sasa": "SASA.IS",
}


def market_symbols(text: str) -> dict[str, list[str]]:
    """Sorgudan piyasa turunu ve Yahoo sembollerini cikarir.
    Doner: {"forex": [...], "metal": [...], "stock": [...], "crypto": [...]}"""
    t = fold(text)
    words = set(re.findall(r"[\w&]+", t))
    out: dict[str, list[str]] = {"forex": [], "metal": [], "stock": [], "crypto": []}
    out["crypto"] = list(dict.fromkeys(COINS[w] for w in words if w in COINS))
    # maden
    if "altin" in t or re.search(r"\bgold\b|\bxau\b", t):
        out["metal"].append("GC=F")
    if "gumus" in t or re.search(r"\bsilver\b|\bxag\b", t):
        out["metal"].append("SI=F")
    # doviz
    wants_try = bool(words & {"tl", "lira", "try", "turk"}) or "turk lirasi" in t
    fx_ctx = bool(words & {"kur", "kuru", "kurlari", "doviz", "kac", "tl", "lira", "try", "fiyat", "fiyati"}) or wants_try
    if not out["crypto"]:
        if words & {"dolar", "usd", "dollar"}:
            if words & {"euro", "eur"} and not wants_try:
                out["forex"].append("EURUSD=X")
            else:
                out["forex"].append("USDTRY=X")
        if words & {"euro", "eur"}:
            if wants_try or "EURUSD=X" not in out["forex"]:
                out["forex"].append("EURTRY=X")
            if words & {"dolar", "usd", "dollar"} and "EURUSD=X" not in out["forex"]:
                out["forex"].append("EURUSD=X")
        if words & {"sterlin", "gbp", "pound"}:
            out["forex"].append("GBPTRY=X" if (wants_try or not words & {"dolar", "usd"}) else "GBPUSD=X")
        if words & {"frank", "chf", "isvicre frangi"}:
            out["forex"].append("CHFTRY=X")
        if words & {"yen", "jpy"}:
            out["forex"].append("JPYTRY=X")
        if not out["forex"] and (words & {"doviz", "kur", "kuru", "kurlari"}):
            out["forex"] += ["USDTRY=X", "EURTRY=X"]
    # hisse / endeks
    if re.search(r"\bbist\s*-?\s*(100|30)?\b|\bxu100\b|borsa istanbul", t):
        out["stock"].append("XU030.IS" if re.search(r"bist\s*-?\s*30\b", t) else "XU100.IS")
    if re.search(r"s\s*&\s*p|sp\s*500|sp500", t):
        out["stock"].append("^GSPC")
    if "nasdaq" in words:
        out["stock"].append("^IXIC")
    if "dow" in words or "dow jones" in t:
        out["stock"].append("^DJI")
    if "dax" in words:
        out["stock"].append("^GDAXI")
    for name, sym in _NAME_TO_TICKER.items():
        if re.search(rf"\b{re.escape(name)}\b", t) and sym not in out["stock"]:
            out["stock"].append(sym)
    for tok in re.findall(r"\b[A-Z]{3,6}(?:\.IS)?\b", text or ""):
        cand = tok if tok in YAHOO_SYMBOLS else (tok + ".IS")
        if cand in YAHOO_SYMBOLS and YAHOO_SYMBOLS[cand][1] in {"stock", "index"} and cand not in out["stock"]:
            out["stock"].append(cand)
    if not out["stock"] and re.search(r"\b(borsa|hisse|hisseler|hisseleri|endeks|piyasa|piyasalar|stocks?)\b", t):
        out["stock"] += ["XU100.IS", "^GSPC"]
    out["forex"] = list(dict.fromkeys(out["forex"]))[:3]
    out["stock"] = out["stock"][:4]
    return out


def market_kind(text: str) -> str | None:
    """'forex' | 'metal' | 'stock' | 'crypto' | None (finans sorgusu degilse)."""
    syms = market_symbols(text)
    for k in ("metal", "forex", "stock", "crypto"):
        if syms[k]:
            return k
    return None


def parse_yahoo_chart(data: Any, symbol: str) -> dict[str, Any] | None:
    """Yahoo chart yanitindan fiyat, onceki kapanis, degisim ve zamani cikarir."""
    try:
        res = ((data or {}).get("chart") or {}).get("result") or []
        meta = res[0].get("meta") or {}
    except (AttributeError, IndexError, TypeError):
        return None
    price_v = meta.get("regularMarketPrice")
    if price_v is None:
        return None
    prev = meta.get("chartPreviousClose")
    if prev is None:
        prev = meta.get("previousClose")
    change = None
    try:
        if prev:
            change = (float(price_v) - float(prev)) / float(prev) * 100.0
    except (TypeError, ValueError, ZeroDivisionError):
        change = None
    ts = meta.get("regularMarketTime")
    when = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ts else ""
    return {
        "symbol": meta.get("symbol") or symbol,
        "name": meta.get("longName") or meta.get("shortName") or "",
        "currency": meta.get("currency") or "",
        "price": float(price_v),
        "previous_close": float(prev) if prev is not None else None,
        "change_pct": change,
        "day_high": meta.get("regularMarketDayHigh"),
        "day_low": meta.get("regularMarketDayLow"),
        "time": when,
        "instrument": meta.get("instrumentType") or "",
    }


def _signed(x: float | None) -> str:
    if x is None:
        return ""
    return ("+" if x >= 0 else "-") + "%" + _fmt_num(abs(x), 2)


async def yahoo_quote(symbol: str, usdtry: float | None = None) -> dict[str, Any]:
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/" + quote_plus(symbol)
           + "?interval=1d&range=5d")
    resp = await safe_get(url, timeout=TIMEOUT, headers={"User-Agent": BROWSER_UA, "Accept": "application/json"})
    if resp.status_code != 200:
        raise RuntimeError(f"Yahoo {symbol}: HTTP {resp.status_code}")
    q = parse_yahoo_chart(resp.json(), symbol)
    if not q:
        raise RuntimeError(f"Yahoo {symbol}: veri yok")
    label, kind = YAHOO_SYMBOLS.get(symbol, (q["name"] or symbol, "stock"))
    cur = q["currency"]
    digits = 4 if kind == "forex" else 2
    parts = [f"Yahoo Finance canlı piyasa verisi. Son fiyat: {_fmt_num(q['price'], digits)} {cur}."]
    if q["previous_close"] is not None:
        parts.append(f"Önceki kapanış: {_fmt_num(q['previous_close'], digits)} {cur}.")
    if q["change_pct"] is not None:
        parts.append(f"Önceki kapanışa göre değişim: {_signed(q['change_pct'])}.")
    if q["day_low"] is not None and q["day_high"] is not None:
        parts.append(f"Gün içi aralık: {_fmt_num(q['day_low'], digits)} - {_fmt_num(q['day_high'], digits)} {cur}.")
    if kind == "metal" and cur == "USD":
        gram_usd = q["price"] / TROY_OUNCE_G
        metal = "altın" if symbol == "GC=F" else "gümüş"
        parts.append(
            f"Bu fiyat 1 troy ons (31,1035 gram) {metal} içindir; hesaplanan 1 gram {metal} = "
            f"{_fmt_num(gram_usd, 2)} USD (ons / 31,1035)."
        )
        if usdtry:
            parts.append(
                f"Hesaplanan gram {metal} TL karşılığı ≈ {_fmt_num(gram_usd * usdtry, 2)} TL "
                f"(gram USD x Yahoo USD/TL {_fmt_num(usdtry, 4)}; kuyumcu alış/satış fiyatı farklı olabilir)."
            )
    if q["time"]:
        parts.append(f"Veri zamanı: {q['time']}.")
    if kind == "forex":
        parts.append("Not: bu canlı piyasa kurudur; ECB referans kuru günde bir kez yayımlanır ve farklı olabilir.")
    quote_url = f"https://finance.yahoo.com/quote/{quote_plus(symbol)}"
    return {
        "id": f"yahoo:{symbol}", "title": f"{label} ({symbol}) - Yahoo Finance canlı",
        "url": quote_url, "summary": " ".join(parts),
        "source": "yahoo", "source_label": "Yahoo", "kind": "price", "fresh": True,
        "published": q["time"], "downloadable": False,
        "market": {"symbol": symbol, "type": kind, "price": q["price"], "currency": cur,
                   "change_pct": q["change_pct"]},
    }


def domain_of(item: dict[str, Any]) -> str:
    """Sonucun bagimsiz kaynak kimligi (alan adi). Google News baglantilarinda yayinci adi kullanilir."""
    from urllib.parse import urlparse

    src = str(item.get("source") or "")
    if src in {"yahoo", "fiyat", "openmeteo"}:
        host = urlparse(str(item.get("url") or "")).hostname or src
        return host.lower().removeprefix("www.")
    url = str(item.get("url") or "")
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if host.endswith("news.google.com"):
        m = re.search(r"Kaynak:\s*(.{2,60}?)\.\s", str(item.get("summary") or "") + " ")
        if m:
            return "gnews:" + fold(m.group(1)).strip()
    if not host:
        return src or "?"
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in {"com", "org", "net", "gov", "edu"} and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def diversify_by_domain(items: list[dict[str, Any]], per_domain: int = 1,
                        keep_first: int = 0) -> list[dict[str, Any]]:
    """Ayni alan adindan gelen fazlaliklari sona atar; tek site ust sonuclari dolduramaz.
    Sira korunur, hicbir sonuc silinmez."""
    head = items[:keep_first]
    rest = items[keep_first:]
    counts: dict[str, int] = {}
    for it in head:
        d = domain_of(it)
        counts[d] = counts.get(d, 0) + 1
    first: list[dict[str, Any]] = []
    later: list[dict[str, Any]] = []
    for it in rest:
        d = domain_of(it)
        if counts.get(d, 0) < per_domain:
            counts[d] = counts.get(d, 0) + 1
            first.append(it)
        else:
            later.append(it)
    return head + first + later


_REL_STOP = {
    "fiyat", "fiyati", "fiyatlari", "bugun", "bugunku", "kac", "tl", "ne", "kadar", "nasil", "guncel",
    "canli", "son", "dakika", "haber", "haberleri", "the", "price", "today", "icin", "durum", "durumu",
    "kuru", "kur", "ve", "ile", "oldu", "yorum",
}


def filter_relevant(items: list[dict[str, Any]], text: str, extra: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    """Baslik/ozetinde sorgunun anahtar kelimelerinden (veya ek piyasa kelimelerinden)
    hicbiri gecmeyen haber/web sonuclarini eler. Hicbir sey kalmazsa orijinali dondurur."""
    toks = [w for w in re.findall(r"\w+", fold(text)) if len(w) > 2 and w not in _REL_STOP]
    stems = {w[:5] for w in toks} | {fold(e)[:5] for e in extra}
    if not stems:
        return items
    keep = []
    for it in items:
        blob = fold(f"{it.get('title') or ''} {it.get('summary') or ''}")
        if any(st in blob for st in stems):
            keep.append(it)
    return keep or items


async def price(text: str) -> list[dict[str, Any]]:
    """Cok kaynakli fiyat/piyasa taramasi: Yahoo (canli) + CoinGecko + ECB/Frankfurter
    + SearXNG taze web + (doviz/altin/borsa icin) Google News + SearXNG haber.
    Sonuclar alan adina gore cesitlendirilir."""
    words = set(re.findall(r"\w+", fold(text)))
    syms = market_symbols(text)
    tasks: list[Any] = []
    labels: list[str] = []
    coins = syms["crypto"] or list(dict.fromkeys(COINS[w] for w in words if w in COINS))
    for c in coins[:2]:
        tasks.append(crypto_price(c)); labels.append("crypto")
    fiats = list(dict.fromkeys(FIAT[w] for w in words if w in FIAT))
    bases = [f for f in fiats if f != "TRY"]
    if syms["forex"] and not bases:
        bases = ["USD", "EUR"] if not syms["metal"] else ["USD"]
    if syms["metal"] and "USD" not in bases:
        bases = ["USD"] + bases
    if not coins and bases and (syms["forex"] or syms["metal"] or words & {"kur", "kuru", "doviz", "tl", "lira", "try", "kac"}):
        tasks.append(fiat_rates(bases[:2])); labels.append("ecb")
    tasks.append(searx_fresh_web(text, limit=10)); labels.append("web")
    market = bool(syms["forex"] or syms["metal"] or syms["stock"])
    if market:
        tasks.append(google_news(text, limit=8)); labels.append("news")
        tasks.append(searx_news(text, limit=8, time_range="week")); labels.append("news")
    results = await asyncio.gather(*tasks, return_exceptions=True)
    groups: dict[str, list[dict[str, Any]]] = {"yahoo": [], "crypto": [], "ecb": [], "web": [], "news": []}
    for lab, r in zip(labels, results):
        if isinstance(r, list):
            groups[lab].extend(x for x in r if isinstance(x, dict))
        elif isinstance(r, dict):
            groups[lab].append(r)

    # Yahoo canli fiyatlar (altin icin TL karsiligi hesabinda USD/TL kullanilir)
    yahoo_syms = syms["metal"] + syms["forex"] + syms["stock"]
    usdtry = None
    if syms["metal"]:
        try:
            u = await yahoo_quote("USDTRY=X")
            usdtry = (u.get("market") or {}).get("price")
            if "USDTRY=X" not in yahoo_syms:
                u["title"] = "Dolar/TL (USDTRY=X) - Yahoo Finance canlı (gram altın TL hesabı için)"
                groups["yahoo"].append(u)
        except Exception:
            usdtry = None
    yres = await asyncio.gather(*[yahoo_quote(s, usdtry) for s in yahoo_syms], return_exceptions=True)
    groups["yahoo"] = [y for y in yres if isinstance(y, dict)] + groups["yahoo"]

    extra: tuple[str, ...] = ()
    if syms["metal"]:
        extra += ("altin", "gold", "ons", "gumus", "silver")
    if syms["forex"]:
        extra += ("dolar", "euro", "sterlin", "doviz", "kur", "usd", "eur", "try", "lira")
    if syms["stock"]:
        extra += ("borsa", "bist", "endeks", "hisse", "xu100", "nasdaq", "piyasa")
    groups["web"] = filter_relevant(groups["web"], text, extra)
    groups["news"] = filter_relevant(groups["news"], text, extra)
    web = diversify_by_domain(groups["web"], per_domain=1)
    news_items = diversify_by_domain(groups["news"], per_domain=1)
    # Harmanlama: canli veri -> ECB/CoinGecko -> farkli alan adlarindan web/haber
    out: list[dict[str, Any]] = []
    out += groups["yahoo"] + groups["crypto"] + groups["ecb"]
    wi, ni = 0, 0
    while wi < len(web) or ni < len(news_items):
        if wi < len(web):
            out.append(web[wi]); wi += 1
        if ni < len(news_items):
            out.append(news_items[ni]); ni += 1
    seen: set[str] = set()
    uniq = []
    for it in out:
        key = str(it.get("url") or it.get("id"))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(it)
    return uniq

async def fetch(kind: str, text: str) -> list[dict[str, Any]]:
    if kind == "hava":
        return await weather(text)
    if kind == "haber":
        return await news(text)
    if kind == "fiyat":
        return await price(text)
    return []
