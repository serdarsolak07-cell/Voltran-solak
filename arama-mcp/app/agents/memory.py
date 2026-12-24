from __future__ import annotations

import re
from typing import Any

from app.store.db import Store

STOP = {
    "bir", "bu", "şu", "o", "ve", "veya", "ile", "icin", "için", "ama", "çok",
    "daha", "gibi", "olan", "olarak", "the", "a", "an", "of", "to", "in", "on",
    "is", "are", "was", "ben", "sen", "mi", "mı", "mu", "mü", "de", "da",
}


def provider_of(model_ref: str | None) -> str:
    if not model_ref:
        return "deepseek"
    if model_ref.startswith("ollama:") or model_ref.startswith("ollama/"):
        return "ollama"
    if model_ref.startswith("deepseek"):
        return "deepseek"
    return "ollama" if ":" not in model_ref else model_ref.split(":", 1)[0]


def tokens(text: str) -> set[str]:
    parts = re.findall(r"[A-Za-z0-9_ğüşöçıİĞÜŞÖÇ]{3,}", (text or "").lower())
    return {p for p in parts if p not in STOP}


class MemoryAgent:
    """Two isolated memory lanes: deepseek (cloud) and ollama (local).

    Similarity is lexical on-device. Ollama transcripts never go to DeepSeek
    and DeepSeek transcripts never go into the Ollama prompt.
    """

    LANES = ("deepseek", "ollama")

    def __init__(self, store: Store) -> None:
        self.store = store

    def write_turn(self, session_id: str, provider: str, user_text: str, assistant_text: str = "") -> str:
        provider = self._lane(provider)
        blob = f"Kullanıcı: {user_text.strip()}"
        if assistant_text.strip():
            blob += f"\nAsistan: {assistant_text.strip()[:800]}"
        mid = self.store.add_memory(
            provider=provider,
            session_id=session_id,
            kind="turn",
            text=blob[:2000],
            keywords=" ".join(sorted(tokens(blob))[:24]),
        )
        self.store.set_session_lane(session_id, provider)
        turns = self.store.memory_count(provider, session_id, kind="turn")
        if turns and turns % 6 == 0:
            self.write_summary(session_id, provider)
        return mid

    def write_summary(self, session_id: str, provider: str) -> str:
        provider = self._lane(provider)
        msgs = self.store.session_messages(session_id, provider=provider)
        users = [m["content"] for m in msgs if m.get("role") == "user"]
        if not users:
            return ""
        summary = "Bu sohbetin özeti: " + " | ".join(u.replace("\n", " ")[:80] for u in users[-4:])
        return self.store.add_memory(
            provider=provider,
            session_id=session_id,
            kind="summary",
            text=summary[:1200],
            keywords=" ".join(sorted(tokens(summary))[:24]),
        )

    def recall(self, session_id: str, provider: str, query: str, limit: int = 5) -> dict[str, Any]:
        provider = self._lane(provider)
        qtok = tokens(query)
        same = self.store.recent_memories(provider, session_id=session_id, limit=4)
        others = self.store.list_memories(provider, exclude_session=session_id, limit=80)
        ranked: list[dict[str, Any]] = []
        for item in others:
            score = self._score(qtok, item)
            if score <= 0:
                continue
            ranked.append({**item, "score": round(score, 3)})
        ranked.sort(key=lambda x: (-x["score"], -float(x.get("created_at") or 0)))
        similar = ranked[:limit]
        return {
            "provider": provider,
            "same_session": same,
            "similar": similar,
            "prompt": self._to_prompt(provider, same, similar),
        }

    def stats(self) -> dict[str, Any]:
        return {
            lane: {
                "memories": self.store.memory_count(lane),
                "sessions": self.store.lane_session_count(lane),
            }
            for lane in self.LANES
        }

    @staticmethod
    def _lane(provider: str) -> str:
        return provider if provider in MemoryAgent.LANES else "deepseek"

    @staticmethod
    def _score(qtok: set[str], item: dict[str, Any]) -> float:
        if not qtok:
            return 0.0
        hay = tokens(item.get("text") or "") | tokens(item.get("keywords") or "")
        if not hay:
            return 0.0
        overlap = len(qtok & hay)
        if overlap == 0:
            return 0.0
        recency = min(1.0, (item.get("created_at") or 0) / 1e12 + 0.01)
        kind_bonus = 0.35 if item.get("kind") == "summary" else 0.0
        return overlap / (len(qtok) + 0.4) + kind_bonus + recency * 0.01

    @staticmethod
    def _to_prompt(provider: str, same: list[dict[str, Any]], similar: list[dict[str, Any]]) -> str:
        label = "DeepSeek bulut belleği" if provider == "deepseek" else "Ollama yerel belleği"
        lines = [
            f"[Hafıza havuzu: {label}. Diğer havuzdaki konuşmalar burada yok.]",
        ]
        if same:
            lines.append("Bu sohbetten:")
            for item in same[-3:]:
                lines.append("- " + (item.get("text") or "").replace("\n", " / ")[:220])
        if similar:
            lines.append("Yakın geçmiş sohbetlerden:")
            for item in similar[:4]:
                lines.append("- " + (item.get("text") or "").replace("\n", " / ")[:220])
        if len(lines) == 1:
            return ""
        return "\n".join(lines)[:1800]
