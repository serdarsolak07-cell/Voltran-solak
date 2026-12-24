from __future__ import annotations

"""Taze veri kaynaklari (anahtar gerektirmez, ucretsiz):
- hava  : Open-Meteo (geocoding + tahmin) -> hava durumu sorgulari
- haber : Google News RSS + SearXNG haber kategorisi (time_range=day/week) -> haber sorgulari
- fiyat : CoinGecko (kripto), Frankfurter/ECB (doviz), SearXNG taze web -> fiyat sorgulari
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
    r"\b(fiyat|fiyati|fiyatlari|price|kac tl|kac lira|kac dolar|kac euro|kur|kuru|doviz|borsa|bitcoin|btc|ethereum|eth|altin|gram altin|dolar|euro|sterlin|coin)\b"
)


def classify(text: str) -> str | None:
    t = fold(text)
    if WEATHER_RE.search(t):
        return "hava"
    if NEWS_RE.search(t):
        return "haber"
    if PRICE_RE.search(t):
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


async def price(text: str) -> list[dict[str, Any]]:
    words = set(re.findall(r"\w+", fold(text)))
    tasks = []
    coins = list(dict.fromkeys(COINS[w] for w in words if w in COINS))
    for c in coins[:2]:
        tasks.append(crypto_price(c))
    fiats = list(dict.fromkeys(FIAT[w] for w in words if w in FIAT))
    wants_try = bool(words & {"tl", "lira", "try", "kur", "kuru", "doviz"})
    bases = [f for f in fiats if f != "TRY"]
    if not coins and bases and (wants_try or len(bases) >= 1) and (words & {"kur", "kuru", "doviz", "tl", "lira", "try", "kac"} or len(fiats) >= 2 or not coins):
        tasks.append(fiat_rates(bases[:2]))
    if not coins:
        tasks.append(searx_fresh_web(text))
    results = await asyncio.gather(*tasks, return_exceptions=True)
    out: list[dict[str, Any]] = []
    for r in results:
        if isinstance(r, list):
            out.extend(r)
        elif isinstance(r, dict):
            out.append(r)
    return out


async def fetch(kind: str, text: str) -> list[dict[str, Any]]:
    if kind == "hava":
        return await weather(text)
    if kind == "haber":
        return await news(text)
    if kind == "fiyat":
        return await price(text)
    return []
