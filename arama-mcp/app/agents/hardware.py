from __future__ import annotations

import os
import re
from typing import Any

from app.config import settings


def vram_gb() -> float:
    env = os.environ.get("VRAM_GB")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    return float(settings.vram_gb)


def recommend_quant(item: dict[str, Any] | None = None) -> dict[str, Any]:
    gb = vram_gb()
    text = " ".join(
        [
            str((item or {}).get("title") or ""),
            str((item or {}).get("id") or ""),
            str((item or {}).get("summary") or ""),
            " ".join((item or {}).get("tags") or []),
        ]
    )
    params = _guess_params_b(text)
    # rough: Q4 ~ 0.6 GB per billion + 1.2 GB context overhead on 6GB cards
    if params is None:
        if gb >= 16:
            pick = "Q5_K_M"
        elif gb <= 8:
            pick = "Q4_K_M"
        else:
            pick = "Q5_K_M"
        note = f"{gb:.0f} GB VRAM varsayılan. Model boyutu belirsiz, {pick} dene."
    else:
        q4 = params * 0.62 + 1.2
        q5 = params * 0.75 + 1.2
        q8 = params * 1.05 + 1.2
        if q4 > gb:
            pick = "Q3_K_M" if params * 0.48 + 1.2 <= gb else "çok büyük — çekme, sadece GGUF linki"
        elif q8 <= gb and gb >= 16 and params <= 14:
            pick = "Q8_0"
        elif q5 <= gb:
            pick = "Q5_K_M"
        else:
            pick = "Q4_K_M"
        note = f"~{params:g}B parametre, {gb:.0f} GB VRAM → {pick} (Q4 tahmini {q4:.1f} GB)"
    return {"vram_gb": gb, "params_b": params, "quant": pick, "note": note}


def _guess_params_b(text: str) -> float | None:
    t = text.lower().replace(",", "")
    m = re.search(r"(\d+\.?\d*)\s*b(?:illion)?\b", t)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+\.?\d*)\s*m\b", t)
    if m:
        return float(m.group(1)) / 1000.0
    return None
