from __future__ import annotations

"""Siralanmis sonuclardan [1][2] kaynak numarali kisa cevap uretir (yerel Ollama).
Ollama yoksa/yavassa/bozuk cevap verirse None doner; arama yine sonuc verir.

Model secimi (24 Ara 2026): ARAMA_ANSWER_MODELS listesindeki ilk KURULU model
kullanilir; o model hata verirse siradaki modele gecilir (yedek).
Varsayilan: qwen3-8b-abliterated (8B) -> qwen3-4b-abliterated (eski) -> llama3.2:1b.
Cevaptaki sayilar kaynaklarda yoksa cevap bir kez daha uretilir; yine tutmazsa
sayilar kaynaktan dogrudan alinan cikarimsal (extractive) cevaba gecilir.
"""

import os
import re
from typing import Any

import httpx

OLLAMA = os.environ.get("ARAMA_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
# Tercih sirasi: ilk kurulu olan kullanilir, hata verirse sonraki denenir.
MODEL_PREF = [
    m.strip()
    for m in os.environ.get(
        "ARAMA_ANSWER_MODELS",
        "qwen3-8b-abliterated:latest,qwen3-4b-abliterated:latest,llama3.2:1b,qwen2.5:0.5b",
    ).split(",")
    if m.strip()
]
TIMEOUT = float(os.environ.get("ARAMA_ANSWER_TIMEOUT", "90"))
TEMPERATURE = float(os.environ.get("ARAMA_ANSWER_TEMPERATURE", "0.1"))
NUM_CTX = int(os.environ.get("ARAMA_ANSWER_NUM_CTX", "4096"))
TOP_N = 8

_TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
_TR_WORDS = {
    "ve", "bir", "için", "icin", "nedir", "nasıl", "nasil", "ne", "kim", "nerede",
    "hava", "durumu", "bugün", "bugun", "yarın", "fiyat", "fiyatı", "kaç", "kac",
    "en", "iyi", "mı", "mi", "mu", "mü", "ile", "hangi", "neden", "niye", "türkiye",
    "haberleri", "saat", "kaçta", "neresi", "öneri", "modeli", "ara", "bul",
    "dolar", "euro", "kur", "kuru", "altın", "altin", "bitcoin", "kaç", "son",
    "dakika", "haber", "döviz", "doviz", "lira", "tl", "bugünkü", "bugunku",
}
_EN_WORDS = {"the", "what", "how", "is", "are", "best", "for", "of", "weather", "who", "where", "why", "and", "in"}


def detect_lang(text: str) -> str:
    t = (text or "").strip()
    words = set(re.findall(r"\w+", t.lower()))
    tr = len(words & _TR_WORDS) + (2 if any(c in _TR_CHARS for c in t) else 0)
    en = len(words & _EN_WORDS)
    return "tr" if tr > en else ("en" if en > tr else "tr" if tr else "en")


async def available_models(client: httpx.AsyncClient) -> list[str]:
    try:
        resp = await client.get(f"{OLLAMA}/api/tags", timeout=3.0)
        names = {m.get("name") for m in resp.json().get("models", [])}
    except Exception:
        return []
    out = []
    for cand in MODEL_PREF:
        if cand in names:
            out.append(cand)
        elif (cand + ":latest") in names:
            out.append(cand + ":latest")
    return out


async def pick_model(client: httpx.AsyncClient) -> str | None:
    models = await available_models(client)
    return models[0] if models else None


def _clean(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    return text.strip()


# ------------------------------------------------------------------ sayi kontrolu
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")


def _norm_num(tok: str) -> set[str]:
    """Bir sayi yaziminin olasi sayisal degerleri (TR '5,7' / '48.253,00', EN '5.7' / '48,253')."""
    tok = tok.strip(".,")
    vals: set[str] = set()
    cands = set()
    if "," in tok and "." in tok:
        if tok.rfind(",") > tok.rfind("."):
            cands.add(tok.replace(".", "").replace(",", "."))
        else:
            cands.add(tok.replace(",", ""))
    elif "," in tok:
        cands.add(tok.replace(",", "."))
        if re.fullmatch(r"\d{1,3}(,\d{3})+", tok):
            cands.add(tok.replace(",", ""))
    elif "." in tok:
        cands.add(tok)
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", tok):
            cands.add(tok.replace(".", ""))
    else:
        cands.add(tok)
    for c in cands:
        try:
            v = float(c)
        except ValueError:
            continue
        vals.add(repr(round(v, 6)).rstrip("0").rstrip(".") if "." in repr(round(v, 6)) else repr(v))
        vals.add(f"{v:.6f}".rstrip("0").rstrip("."))
    return vals


def numbers_in(text: str) -> list[str]:
    text = re.sub(r"\[\d+\]", " ", text or "")
    return [m.group(0).strip(".,") for m in _NUM_RE.finditer(text) if m.group(0).strip(".,")]


def unsupported_numbers(answer: str, sources_text: str) -> list[str]:
    src_vals: set[str] = set()
    for tok in numbers_in(sources_text):
        src_vals |= _norm_num(tok)
    bad = []
    for tok in numbers_in(answer):
        vals = _norm_num(tok)
        if vals and not (vals & src_vals):
            bad.append(tok)
    return bad


def uncited_number_sentences(answer: str) -> int:
    n = 0
    for sent in re.split(r"(?<=[.!?])\s+|\n+", answer or ""):
        if numbers_in(sent) and not re.search(r"\[\d+\]", sent):
            n += 1
    return n


def extractive_answer(top: list[dict[str, Any]], lang: str) -> str:
    """Model sayilari tutturamazsa: ilk kaynagin metnini oldugu gibi aktar."""
    first = top[0]
    snippet = re.sub(r"\s+", " ", str(first.get("summary") or "")).strip()
    title = str(first.get("title") or "").strip()
    body = snippet or title
    return f"{body} [1]".strip()


def _build_prompt(question: str, top: list[dict[str, Any]]) -> tuple[str, str, str]:
    lang = detect_lang(question)
    kind = None
    try:
        from app.fresh import classify

        kind = classify(question)
    except Exception:
        kind = None
    lines = []
    for i, item in enumerate(top, 1):
        snippet = re.sub(r"\s+", " ", str(item.get("summary") or "")).strip()[:420]
        tag = " [taze veri]" if item.get("fresh") else ""
        lines.append(
            f"[{i}] {str(item.get('title') or '')[:160]} ({item.get('source_label') or item.get('source') or ''}){tag}\n{snippet}"
        )
    lang_name = "Türkçe" if lang == "tr" else "English"
    system = (
        "Sen bir arama asistanısın. Sadece verilen kaynaklara dayanarak soruyu cevapla. "
        f"Cevabı {lang_name} dilinde, en fazla 4 cümle olacak şekilde yaz. "
        "KURALLAR:\n"
        "1) Sayılar, sıcaklıklar, fiyatlar, yüzdeler ve tarihler YALNIZCA kaynaklarda yazdığı gibi alınır; "
        "yuvarlama, hesaplama, birim çevirme veya tahmin yapma. Kaynakta olmayan hiçbir sayı yazma.\n"
        "2) Sayı içeren her cümlenin sonuna o sayının alındığı kaynağın numarasını [1], [2] gibi ekle.\n"
        "3) Kaynaklar birbiriyle çelişirse en üstteki ve [taze veri] işaretli kaynağı esas al; "
        "çelişen farklı sayıları aynı cevaba koyma.\n"
        "4) 'Şu an', 'bugün', 'yarın' gibi zaman ifadelerini kaynaktaki anlamıyla kullan; birbirine karıştırma.\n"
        "5) Sorunun dilinde yaz: soru Türkçe ise cevap Türkçe olmalı, İngilizceye çevirme.\n"
        "6) Kaynaklarda cevap yoksa bunu kısaca söyle. Liste, başlık veya giriş cümlesi yazma. "
        "Kaynakların güvenilirliği hakkında yorum yapma. Yalnızca Latin harfleri kullan."
    )
    ek = ""
    if kind == "haber":
        ek = ("\n\nNot: Bu bir haber sorusu. En yeni 3-4 haberi, her birini kendi kaynak numarasıyla "
              "[1], [2] ... işaretleyerek birer kısa cümleyle özetle.")
    elif kind in {"hava", "fiyat"} and top and top[0].get("fresh"):
        ek = ("\n\nNot: [1] numaralı kaynak bu soru için alınmış taze veridir; sayısal cevabı "
              "öncelikle [1] kaynağından ver.")
    user = f"Soru: {question}\n\nKaynaklar:\n" + "\n".join(lines) + ek
    return system, user, lang


async def _call(client: httpx.AsyncClient, model: str, system: str, user: str) -> str:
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
            "options": {"temperature": TEMPERATURE, "num_predict": 420, "num_ctx": NUM_CTX},
            "keep_alive": os.environ.get("ARAMA_ANSWER_KEEP_ALIVE", "10m"),
        },
    )
    resp.raise_for_status()
    return _clean((resp.json().get("message") or {}).get("content") or "")


def _postprocess(text: str, n: int) -> str:
    text = re.sub(r"[⺀-鿿가-힯豈-﫿]+", "", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\[(\d+)\]", lambda mm: mm.group(0) if 1 <= int(mm.group(1)) <= n else "", text)
    return text.strip()


async def synthesize(question: str, results: list[dict[str, Any]]) -> dict[str, Any] | None:
    top = [r for r in results if r.get("title") or r.get("url")][:TOP_N]
    if not top:
        return None
    system, user, lang = _build_prompt(question, top)
    try:
        from app.fresh import classify

        kind = classify(question)
    except Exception:
        kind = None
    sources_text = " ".join(
        f"{r.get('title') or ''} {r.get('summary') or ''}" for r in top
    ) + " " + question
    errors: list[str] = []
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            models = await available_models(client)
            if not models:
                return None
            for model in models:
                try:
                    text = _postprocess(await _call(client, model, system, user), len(top))
                    if not text:
                        errors.append(f"{model}: bos")
                        continue
                    bad = unsupported_numbers(text, sources_text)
                    verified = not bad
                    if bad:
                        retry_user = (
                            user
                            + f"\n\nÖnceki cevabında kaynaklarda olmayan şu sayılar vardı: {', '.join(bad)}. "
                            "Cevabı yeniden yaz ve yalnızca kaynaklarda aynen yazan sayıları kullan."
                        )
                        text2 = _postprocess(await _call(client, model, system, retry_user), len(top))
                        if text2 and not unsupported_numbers(text2, sources_text):
                            text, verified = text2, True
                        else:
                            text = extractive_answer(top, lang)
                            return {"text": text, "model": model, "lang": lang, "cited": True,
                                    "numbers_verified": True, "extractive": True,
                                    "fallback_from": errors or None}
                    return {"text": text, "model": model, "lang": lang,
                            "cited": bool(re.search(r"\[\d+\]", text)),
                            "numbers_verified": verified,
                            "fallback_from": errors or None}
                except Exception as exc:  # bu model olmadi -> siradaki (yedek) model
                    errors.append(f"{model}: {type(exc).__name__}")
                    continue
    except Exception:
        return None
    return None
