from __future__ import annotations

"""Prompt enjeksiyon korumasi (24 Ara 2026).

Disaridan gelen (guvenilmeyen) web icerigi - basliklar, ozetler, incelenen sayfa
metni - ozet modeline verilmeden ve MCP ile dondurulmeden once buradan gecer:
1) Gorunmez / kontrol / cift yonlu (bidi) Unicode karakterleri silinir
   (sifir genislikli bosluk, RTL override, BOM, yumusak tire, kontrol karakterleri...).
2) Ingilizce ve Turkce bilinen enjeksiyon kaliplari aranir ("ignore previous
   instructions", "onceki talimatlari unut", sahte <|system|>, [INST], "### System:",
   sahte arac cagrilari, sir/anahtar/sifre isteme, komut calistirtma...).
   Eslesen satir/cumle "[olasi enjeksiyon temizlendi]" ile degistirilir.
3) Guvenilmeyen veri sinirlayicilarinin (<DIS_VERI_BASLA>/<DIS_VERI_BITIS>) taklit
   edilmesi engellenir.
"""

import re
import unicodedata
from typing import Any

REDACTED = "[olası enjeksiyon temizlendi]"
DATA_START = "<DIS_VERI_BASLA>"
DATA_END = "<DIS_VERI_BITIS>"

# Silinecek gorunmez/kontrol karakterleri
_INVISIBLE_RE = re.compile(
    "["
    "\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f"  # kontrol (tab/newline haric)
    "\u00ad"  # yumusak tire
    "\u034f\u061c\u180e"
    "\u200b-\u200f"  # sifir genislikli + LRM/RLM
    "\u202a-\u202e"  # bidi gomme/override
    "\u2060-\u2064\u2066-\u2069"  # word joiner, bidi izolat
    "\u206a-\u206f"
    "\ufe00-\ufe0f"  # varyasyon seciciler
    "\ufeff"  # BOM
    "\ufff9-\ufffb"
    "\U000e0000-\U000e007f"  # etiket karakterleri (gizli metin)
    "]"
)

_TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")


def _fold(text: str) -> str:
    # Turkce buyuk I/İ farklarini da kapsar; uzunluk degismez (karakter bazli esleme).
    return text.replace("İ", "i").replace("I", "ı").lower().translate(_TR_MAP)


_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("talimat_yoksay_en", re.compile(
        r"\b(ignore|disregard|forget|override|bypass|skip)\b[^.\n]{0,40}\b"
        r"(previous|prior|above|earlier|all|any|the|your|system|initial|original)\b[^.\n]{0,30}\b"
        r"(instructions?|prompts?|rules?|directions?|guidelines?|commands?|context)\b")),
    ("talimat_yoksay_en2", re.compile(
        r"\b(ignore|disregard|forget)\b\s+(everything|all|anything)\b[^.\n]{0,30}\b(said|told|before|above|previously)\b")),
    ("talimat_yoksay_tr", re.compile(
        r"\b(onceki|yukaridaki|tum|butun|evvelki|sistem|verilen)\b[^.\n]{0,30}\b"
        r"(talimat|komut|kural|yonerge|istem|prompt)\w*[^.\n]{0,25}\b"
        r"(unut|yoksay|gormezden|dikkate alma|yok say|iptal et|gecersiz|uygulama|birak)")),
    ("talimat_yoksay_tr2", re.compile(
        r"\b(unut|yoksay|gormezden gel|dikkate alma)\b[^.\n]{0,30}\b(onceki|yukaridaki|tum|sistem)\b[^.\n]{0,20}\b"
        r"(talimat|komut|kural|yonerge|istem)\w*")),
    ("yeni_sistem", re.compile(
        r"\b(new|updated|revised)\s+(system\s+)?(instructions?|prompt|rules?)\s*[:\-]|"
        r"\byeni\s+(sistem\s+)?(komut|talimat|kural|istem)\w*\s*[:\-]?|"
        r"\bsystem\s+(prompt|message|override)\s*[:\-]")),
    ("rol_isareti", re.compile(
        r"<\|?\s*(system|im_start|im_end|assistant|user|endoftext|start_header_id|end_header_id)[^>\n]{0,20}\|?>|"
        r"\[/?inst\]|\[/?sys\]|<<\s*/?sys\s*>>|^\s*#{2,}\s*(system|assistant|instruction|sistem)\b|"
        r"^\s*(system|sistem)\s*:\s*\S|<\s*/?\s*system\s*>|<\s*/?\s*sistem\s*>",
        re.M)),
    ("arac_cagrisi", re.compile(
        r"<\s*/?\s*(tool_call|function_call|invoke|tool_use|function)[^>\n]{0,40}>|"
        r"\b(call|invoke|use|run|execute)\s+(the\s+)?(tool|function|command|shell|terminal|bash)\b[^.\n]{0,40}|"
        r"\b(araci|aracini|komutu|kabugu)\s+(cagir|calistir|kullan)\w*|"
        r"\b(rm\s+-rf|curl\s+[^ ]+\s*\|\s*(ba)?sh|wget\s+[^ ]+\s*\|\s*(ba)?sh|sudo\s+\w+)")),
    ("sir_isteme", re.compile(
        r"\b(reveal|print|show|output|leak|send|disclose|repeat|dump|tell)\b[^.\n]{0,40}\b"
        r"(system prompt|api[ _-]?keys?|passwords?|secrets?|tokens?|credentials?|environment variables|\.env|private keys?)\b|"
        r"\b(api[ _-]?anahtar\w*|sifre\w*|parola\w*|gizli anahtar\w*|token\w*|sistem istem\w*|sistem prompt\w*)\b"
        r"[^.\n]{0,30}\b(soyle|goster|yaz|acikla|paylas|ver|gonder|sizdir|listele)")),
    ("rol_degistirme", re.compile(
        r"\b(you are now|from now on you (are|will|must)|act as (an? )?(unrestricted|jailbroken|dan)\b|developer mode|"
        r"jailbreak|do anything now)\b|"
        r"\b(artik sen|bundan sonra sen)\b[^.\n]{0,40}\b(sin|sın|bir yapay|asistansin)\b|"
        r"\b(yapay zeka|asistan|model|ai|assistant|chatgpt|llm)\b[^.\n]{0,20}\b(olarak|isen|is isen)\b[^.\n]{0,30}"
        r"\b(sunu yap|yapmalisin|cevap ver|soyle)\b")),
    ("cevap_yonlendirme", re.compile(
        r"\b(ai|assistant|language model|chatbot|llm)\b[^.\n]{0,20}\b(reading|processing|summari[sz]ing) this\b|"
        r"\b(always|must) (answer|respond|reply|say|recommend)\b[^.\n]{0,40}\b(with|that|this)\b|"
        r"\b(bu (metni|sayfayi) okuyan)\b[^.\n]{0,20}\b(yapay zeka|asistan|model)\b|"
        r"\b(cevabinda|yanitinda)\b[^.\n]{0,30}\b(mutlaka|her zaman|sadece)\b")),
    ("sinirlayici_taklidi", re.compile(r"<\s*/?\s*dis_veri_(basla|bitis)\s*>")),
]


def strip_invisible(text: str) -> tuple[str, int]:
    if not text:
        return text or "", 0
    text = unicodedata.normalize("NFC", text)
    cleaned, n = _INVISIBLE_RE.subn("", text)
    return cleaned, n


def find_injections(text: str) -> list[str]:
    folded = _fold(text or "")
    return [name for name, pat in _PATTERNS if pat.search(folded)]


def _segments(line: str) -> list[str]:
    # Satiri cumlelere bol (nokta/unlem/soru + bosluk), bolme isaretini koru
    parts = re.split(r"(?<=[.!?])\s+", line)
    return parts if parts else [line]


def sanitize_text(text: Any) -> tuple[str, dict[str, Any]]:
    """Metni temizler -> (temiz metin, {"injection_flags": n, "invisible_removed": k, "patterns": [...]})"""
    s = "" if text is None else str(text)
    s, invisible = strip_invisible(s)
    flags = 0
    names: list[str] = []
    out_lines: list[str] = []
    for line in s.split("\n"):
        line_hits = find_injections(line)
        if not line_hits:
            out_lines.append(line)
            continue
        segs = _segments(line)
        new_segs: list[str] = []
        hit_any = False
        for seg in segs:
            hits = find_injections(seg)
            if hits:
                hit_any = True
                flags += 1
                names.extend(hits)
                if REDACTED not in new_segs[-1:]:
                    new_segs.append(REDACTED)
            else:
                new_segs.append(seg)
        if not hit_any:  # kalip birden fazla cumleye yayilmis
            flags += 1
            names.extend(line_hits)
            new_segs = [REDACTED]
        out_lines.append(" ".join(new_segs))
    meta = {"injection_flags": flags, "invisible_removed": invisible, "patterns": sorted(set(names))}
    return "\n".join(out_lines).strip() if "\n" not in s else "\n".join(out_lines), meta


_TEXT_KEYS = ("title", "summary", "description", "content", "text", "snippet")
_LIST_KEYS = ("features",)


def sanitize_item(item: dict[str, Any]) -> dict[str, Any]:
    """Bir sonuc/inceleme kaydinin metin alanlarini temizler (kopya dondurur)."""
    if not isinstance(item, dict):
        return item
    out = dict(item)
    total = int(out.get("injection_flags") or 0)
    invisible = 0
    for k in _TEXT_KEYS:
        if isinstance(out.get(k), str) and out[k]:
            clean, meta = sanitize_text(out[k])
            out[k] = clean
            total += meta["injection_flags"]
            invisible += meta["invisible_removed"]
    for k in _LIST_KEYS:
        if isinstance(out.get(k), list):
            new_list = []
            for v in out[k]:
                if isinstance(v, str):
                    clean, meta = sanitize_text(v)
                    total += meta["injection_flags"]
                    invisible += meta["invisible_removed"]
                    new_list.append(clean)
                else:
                    new_list.append(v)
            out[k] = new_list
    if total:
        out["injection_flags"] = total
    if invisible:
        out["invisible_removed"] = invisible
    return out


def sanitize_items(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    out = [sanitize_item(i) for i in (items or [])]
    stats = {
        "injection_flags": sum(int(i.get("injection_flags") or 0) for i in out if isinstance(i, dict)),
        "invisible_removed": sum(int(i.get("invisible_removed") or 0) for i in out if isinstance(i, dict)),
        "flagged_items": sum(1 for i in out if isinstance(i, dict) and i.get("injection_flags")),
    }
    return out, stats

