from __future__ import annotations

"""Siralanmis sonuclardan [1][2] kaynak numarali kisa cevap uretir (yerel Ollama).
Ollama yoksa/yavassa/bozuk cevap verirse None doner; arama yine sonuc verir."""

import os
import re
from typing import Any

import httpx

OLLAMA = os.environ.get("ARAMA_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
# Tercih sirasi: ilk kurulu olan kullanilir.
MODEL_PREF = [
    m.strip()
    for m in os.environ.get(
        "ARAMA_ANSWER_MODELS", "qwen3-4b-abliterated:latest,llama3.2:1b,qwen2.5:0.5b"
    ).split(",")
    if m.strip()
]
TIMEOUT = float(os.environ.get("ARAMA_ANSWER_TIMEOUT", "30"))
TOP_N = 8

_TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
_TR_WORDS = {
    "ve", "bir", "için", "icin", "nedir", "nasıl", "nasil", "ne", "kim", "nerede",
    "hava", "durumu", "bugün", "bugun", "yarın", "fiyat", "fiyatı", "kaç", "kac",
    "en", "iyi", "mı", "mi", "mu", "mü", "ile", "hangi", "neden", "niye", "türkiye",
    "haberleri", "saat", "kaçta", "neresi", "öneri", "modeli", "ara", "bul",
}
_EN_WORDS = {"the", "what", "how", "is", "are", "best", "for", "of", "weather", "who", "where", "why", "and", "in"}

_cached_model: str | None = None


def detect_lang(text: str) -> str:
    t = (text or "").strip()
    words = set(re.findall(r"\w+", t.lower()))
    tr = len(words & _TR_WORDS) + (2 if any(c in _TR_CHARS for c in t) else 0)
    en = len(words & _EN_WORDS)
    return "tr" if tr > en else ("en" if en > tr else "tr" if tr else "en")


async def pick_model(client: httpx.AsyncClient) -> str | None:
    global _cached_model
    if _cached_model:
        return _cached_model
    try:
        resp = await client.get(f"{OLLAMA}/api/tags", timeout=3.0)
        names = {m.get("name") for m in resp.json().get("models", [])}
    except Exception:
        return None
    for cand in MODEL_PREF:
        if cand in names or (cand + ":latest") in names:
            _cached_model = cand
            return cand
    return None


def _clean(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    return text.strip()


async def synthesize(question: str, results: list[dict[str, Any]]) -> dict[str, Any] | None:
    top = [r for r in results if r.get("title") or r.get("url")][:TOP_N]
    if not top:
        return None
    lang = detect_lang(question)
    lines = []
    for i, item in enumerate(top, 1):
        snippet = re.sub(r"\s+", " ", str(item.get("summary") or "")).strip()[:300]
        lines.append(f"[{i}] {str(item.get('title') or '')[:160]} ({item.get('source_label') or item.get('source') or ''})\n{snippet}")
    lang_name = "Türkçe" if lang == "tr" else "English"
    system = (
        "Sen bir arama asistanısın. Sadece verilen kaynaklara dayanarak soruyu cevapla. "
        f"Cevabı {lang_name} dilinde, en fazla 4 cümle olacak şekilde yaz. "
        "Kullandığın her bilginin sonuna kaynak numarasını [1], [2] gibi ekle. "
        "Kaynaklarda cevap yoksa bunu kısaca söyle. Liste, başlık veya giriş cümlesi yazma. "
        "Kaynaklarda olmayan sayı, tarih veya bilgi ekleme; kaynakların güvenilirliği hakkında yorum yapma. "
        "Yalnızca Latin harfleri kullan."
    )
    user = f"Soru: {question}\n\nKaynaklar:\n" + "\n".join(lines)
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            model = await pick_model(client)
            if not model:
                return None
            resp = await client.post(
                f"{OLLAMA}/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "think": False,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "options": {"temperature": 0.2, "num_predict": 260},
                    "keep_alive": "10m",
                },
            )
            resp.raise_for_status()
            text = _clean((resp.json().get("message") or {}).get("content") or "")
    except Exception:
        return None
    if not text:
        return None
    # Baska alfabelerden (Cince vb.) sizan kelimeleri at
    text = re.sub(r"[⺀-鿿가-힯豈-﫿]+", "", text)
    text = re.sub(r"[ 	]{2,}", " ", text)
    # Gecersiz kaynak numaralarini temizle
    n = len(top)
    text = re.sub(r"\[(\d+)\]", lambda mm: mm.group(0) if 1 <= int(mm.group(1)) <= n else "", text)
    return {"text": text.strip(), "model": model, "lang": lang, "cited": bool(re.search(r"\[\d+\]", text))}
