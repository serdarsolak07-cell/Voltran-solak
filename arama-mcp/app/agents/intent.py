from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from app.llm.router import LLMRouter


INTENT_SCHEMA = {
    "ready": "bool — kullanıcı ne istediğini yeterince net söyledi mi",
    "query": "GitHub/HF arama sorgusu (İngilizce anahtar kelimeler tercih)",
    "github_query": "GitHub search syntax ile geliştirilmiş sorgu",
    "hf_query": "Hugging Face model/dataset arama sorgusu",
    "targets": "list: model, dataset, space, repo, code",
    "language": "varsa programlama dili",
    "task": "ör. text-generation, image-classification, rag, agent, asr",
    "constraints": "lisans, boyut, quant, yıldız eşiği gibi kısıtlar",
    "clarifying_question": "ready=false ise sorulacak tek net soru",
    "summary_tr": "kullanıcının isteğinin kısa Türkçe özeti",
}


SYSTEM = f"""Sen niyet çıkarım ajanısın. Kullanıcı GitHub ve Hugging Face'te model, kod veya repo arıyor.
Sohbet geçmişinden yapılandırılmış JSON üret. Başka metin yazma.

JSON alanları:
{json.dumps(INTENT_SCHEMA, ensure_ascii=False, indent=2)}

Kurallar:
- Kullanıcı model, LoRA, adapter, eğitim, kod, abliterated, GGUF, repo veya örnek istiyorsa ready=true.
- Soru sorma. Belirsiz olsa bile en iyi arama sorgusunu yaz.
- "örnek ver", "bul", "ara", "göster", "istiyorum" ready=true yapar.
- query kısa İngilizce anahtarlar olsun: "abliterated lora adapter coding".
- hf_query model odaklı, github_query kod/eğitim odaklı olsun.
- Sadece JSON döndür.
"""


class IntentAgent:
    def __init__(self, router: LLMRouter) -> None:
        self.router = router

    async def extract(
        self,
        messages: list[dict[str, str]],
        model_ref: str | None = None,
        force: bool = False,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        user_text = " ".join(
            str(m.get("content") or "") for m in messages if m.get("role") == "user"
        ).strip()
        if len(user_text) < 2:
            return {
                "ready": False,
                "query": "",
                "github_query": "",
                "hf_query": "",
                "targets": [],
                "language": "",
                "task": "",
                "constraints": {},
                "clarifying_question": "Ne aradığını bir cümleyle yazabilir misin?",
                "summary_tr": "",
            }
        heuristic = self.heuristic(messages, force=force)
        try:
            completion = self.router.complete_json(
                [
                    {"role": "system", "content": SYSTEM},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"messages": messages[-12:], "force_search": force},
                            ensure_ascii=False,
                        ),
                    },
                ],
                model_ref=model_ref,
            )
            raw = await asyncio.wait_for(completion, timeout=timeout) if timeout else await completion
            parsed = self._parse_json(raw)
            merged = {**heuristic, **{k: v for k, v in parsed.items() if v not in (None, "", [])}}
            if force or heuristic.get("ready"):
                merged["ready"] = True
            if not merged.get("query"):
                merged["query"] = heuristic["query"]
            if heuristic.get("hf_query"):
                merged["hf_query"] = heuristic["hf_query"]
            if heuristic.get("github_query"):
                merged["github_query"] = heuristic["github_query"]
            return merged
        except asyncio.TimeoutError:
            heuristic["extract_error"] = f"niyet çıkarımı {timeout}s içinde bitmedi"
            if force or heuristic.get("ready"):
                heuristic["ready"] = True
            return heuristic
        except Exception as exc:
            heuristic["extract_error"] = str(exc)
            if force:
                heuristic["ready"] = True
            return heuristic

    def heuristic(self, messages: list[dict[str, str]], force: bool = False) -> dict[str, Any]:
        user_texts = [m["content"] for m in messages if m.get("role") == "user"]
        last = user_texts[-1] if user_texts else ""
        blob = " ".join(user_texts[-4:])
        query, hf_q, gh_q, ready_hint = self._build_queries(last or blob)
        triggers = (
            "ara", "bul", "indir", "link", "github", "huggingface", "hf",
            "model", "repo", "örnek", "ornek", "ver", "göster", "goster",
            "istiyorum", "lora", "adapter", "gguf", "abliterat", "uncensor",
            "eğitim", "egitim", "kod", "code",
        )
        ready = force or ready_hint or any(t in last.lower() for t in triggers)
        return {
            "ready": bool(ready and len(query) >= 3),
            "query": query,
            "github_query": gh_q or query,
            "hf_query": hf_q or query,
            "targets": ["model", "repo"],
            "language": self._guess_lang(blob),
            "task": "text-generation" if "abliterat" in last.lower() or "lora" in last.lower() else "",
            "constraints": {},
            "clarifying_question": "",
            "summary_tr": last[:180],
        }

    @staticmethod
    def _guess_lang(text: str) -> str:
        t = text.lower()
        mapping = {
            "python": "python",
            "javascript": "javascript",
            "typescript": "typescript",
            "rust": "rust",
            "go ": "go",
            "golang": "go",
            "java": "java",
            "c++": "c++",
            "cpp": "c++",
        }
        for k, v in mapping.items():
            if k in t:
                return v
        return ""

    _TR_EN = {
        "lokal": "local",
        "yerel": "local",
        "yerelde": "local",
        "kucuk": "small",
        "küçük": "small",
        "buyuk": "large",
        "büyük": "large",
        "ornek": "example",
        "örnek": "example",
        "ornegi": "example",
        "örneği": "example",
        "ornekleri": "examples",
        "kod": "code",
        "depo": "repository",
        "ajan": "agent",
        "sohbet": "chat",
        "konusma": "speech",
        "konuşma": "speech",
        "ses": "audio",
        "goruntu": "vision",
        "görüntü": "vision",
        "ceviri": "translation",
        "çeviri": "translation",
        "ozet": "summarization",
        "özet": "summarization",
        "siniflandirma": "classification",
        "sınıflandırma": "classification",
        "turkce": "turkish",
        "türkçe": "turkish",
        "modeli": "model",
        "modelleri": "models",
        "metin": "text",
        "uretim": "generation",
        "üretim": "generation",
        "egitim": "training",
        "eğitim": "training",
        "egitimi": "training",
        "eğitimi": "training",
        "egtimi": "training",
        "calisan": "working",
        "çalışan": "working",
        "yazan": "coding",
        "kodlayan": "coding",
        "adapter": "adapter",
        "adaptör": "adapter",
        "adaptoru": "adapter",
        "cod": "code",
        "code": "code",
        "lora": "lora",
        "abliterated": "abliterated",
        "abliterate": "abliterated",
        "uncensored": "uncensored",
        "sansursuz": "uncensored",
        "sansürsüz": "uncensored",
        "sikistirilmis": "gguf",
        "sıkıştırılmış": "gguf",
        "quant": "gguf",
        # genel web / günlük sorgular
        "hava": "weather",
        "durumu": "",
        "haber": "news",
        "haberleri": "news",
        "fiyat": "price",
        "fiyatı": "price",
        "fiyati": "price",
        "tarif": "recipe",
        "tarifi": "recipe",
        "nedir": "",
        "nasıl": "how",
        "nasil": "how",
        "nerede": "where",
        "bugün": "today",
        "bugun": "today",
        "yarın": "tomorrow",
        "görsel": "image",
        "gorsel": "image",
        "resim": "image",
        "video": "video",
        "müzik": "music",
        "muzik": "music",
        "oyun": "game",
        "arama": "search",
        "motoru": "engine",
        "veri": "data",
        "verisi": "data",
        "kümesi": "dataset",
        "veritabanı": "database",
        "sunucu": "server",
        "uygulama": "application",
        "uygulaması": "application",
        "kütüphane": "library",
        "kutuphane": "library",
        "araç": "tool",
        "aracı": "tool",
        "hızlı": "fast",
        "hizli": "fast",
        "ücretsiz": "free",
        "ucretsiz": "free",
        "açık": "open",
        "kaynak": "source",
        "belge": "document",
        "doküman": "document",
        "makale": "paper",
        "sesli": "voice",
        "asistan": "assistant",
        "asistanı": "assistant",
    }

    DOMAIN = (
        "lora", "adapter", "qlora", "peft", "finetune", "training", "abliterated",
        "uncensored", "gguf", "ggml", "llama", "qwen", "mistral", "deepseek",
        "phi", "gemma", "coding", "code", "rag", "embedding", "ollama",
        "instruct", "chat", "vision", "whisper",
    )

    @classmethod
    def _build_queries(cls, text: str) -> tuple[str, str, str, bool]:
        normalized = cls._normalize(text)
        query = cls._to_search_query(normalized)
        found = [w for w in cls.DOMAIN if re.search(rf"\b{re.escape(w)}\b", normalized, flags=re.I)]
        # keep original technical tokens even if misspelled slightly
        if re.search(r"abliterat", text, flags=re.I) and "abliterated" not in found:
            found.insert(0, "abliterated")
        if re.search(r"\blora\b", text, flags=re.I) and "lora" not in found:
            found.insert(0, "lora")
        rare_first = (
            "abliterated", "uncensored", "lora", "qlora", "adapter", "peft",
            "gguf", "coding", "training",
        )
        found = [w for w in rare_first if w in found] + [w for w in found if w not in rare_first]
        hf_q = " ".join(found[:4]) or query
        gh_parts = [w for w in found if w in {"lora", "adapter", "training", "coding", "peft", "qlora", "finetune"}]
        if "code" in found or "coding" in found:
            gh_parts.append("training")
        gh_q = " ".join(dict.fromkeys(gh_parts + found[:3])) or query
        ready = len(found) >= 1 or len(query.split()) >= 2
        return query, hf_q, gh_q, ready

    @classmethod
    def _normalize(cls, text: str) -> str:
        t = text
        reps = (
            (r"eğit\w*", "training"),
            (r"egit\w*", "training"),
            (r"egt\w*", "training"),
            (r"örnek\w*", "examples"),
            (r"ornek\w*", "examples"),
            (r"kod yazan", "coding"),
            (r"\bcod\b", "code"),
            (r"abliterat\w*", "abliterated"),
            (r"uncensor\w*", "uncensored"),
        )
        for pat, repl in reps:
            t = re.sub(pat, repl, t, flags=re.I)
        return t

    @classmethod
    def _to_search_query(cls, text: str) -> str:
        cleaned = re.sub(r"[^\w\s\-\+\./]", " ", text, flags=re.UNICODE)
        stop = {
            "bir", "sistem", "yap", "istiyorum", "lütfen", "lutfen", "bana", "icin",
            "için", "ara", "bul", "indir", "link", "ver", "et", "ve", "veya", "the",
            "a", "an", "of", "on", "in", "to", "with", "github", "huggingface",
            "ile", "calisan", "working", "gibi",
        }
        tokens: list[str] = []
        for raw in cleaned.split():
            t = raw.lower()
            if t in stop or len(t) < 2:
                continue
            mapped = cls._TR_EN.get(t, raw)
            if mapped and mapped.lower() not in {x.lower() for x in tokens}:
                tokens.append(mapped)
        return " ".join(tokens[:12]).strip()

    @staticmethod
    def _parse_json(raw: str) -> dict[str, Any]:
        raw = raw.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?", "", raw).strip()
            raw = re.sub(r"```$", "", raw).strip()
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if match:
            raw = match.group(0)
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON object değil")
        return data
