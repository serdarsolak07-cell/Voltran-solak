from __future__ import annotations

from typing import Any

DEFAULTS: dict[str, Any] = {
    "results_per_source": 6,
    "total_results": 60,
    "min_stars": 0,
    "deep_search": False,
    "auto_search": True,
    "hide_gated": False,
    "max_auto_download_mb": 50,
    "intent_timeout_seconds": 15,
    "sources": {},
    "mcp_enabled": True,
    "mcp_auth_token": "",
    "a2a_enabled": True,
    "public_base_url": "",
}

LIMITS: dict[str, tuple[int, int]] = {
    "results_per_source": (1, 25),
    "total_results": (10, 200),
    "min_stars": (0, 1_000_000),
    "max_auto_download_mb": (1, 5_000),
    "intent_timeout_seconds": (3, 180),
}

BOOL_KEYS = ("deep_search", "auto_search", "hide_gated", "mcp_enabled", "a2a_enabled")

STRING_LIMITS: dict[str, int] = {
    "mcp_auth_token": 200,
    "public_base_url": 240,
}


def _clamp(value: Any, bounds: tuple[int, int], fallback: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return fallback
    low, high = bounds
    return max(low, min(high, number))


def _clean_string(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


def normalize(raw: dict[str, Any] | None, channel_defaults: dict[str, bool]) -> dict[str, Any]:
    """Merge stored values over defaults and keep every field inside its bounds."""
    raw = raw or {}
    clean: dict[str, Any] = {}
    for key, bounds in LIMITS.items():
        clean[key] = _clamp(raw.get(key, DEFAULTS[key]), bounds, int(DEFAULTS[key]))
    for key in BOOL_KEYS:
        clean[key] = bool(raw.get(key, DEFAULTS[key]))
    for key, limit in STRING_LIMITS.items():
        clean[key] = _clean_string(raw.get(key, DEFAULTS[key]), limit)
    base_url = clean["public_base_url"].rstrip("/")
    clean["public_base_url"] = base_url if base_url.startswith(("http://", "https://")) else ""
    stored_sources = raw.get("sources") or {}
    clean["sources"] = {
        cid: bool(stored_sources.get(cid, default)) for cid, default in channel_defaults.items()
    }
    return clean


def defaults_for(channels: list[dict[str, Any]]) -> dict[str, Any]:
    base = {k: v for k, v in DEFAULTS.items() if k != "sources"}
    base["sources"] = {c["id"]: bool(c.get("default", True)) for c in channels}
    return base
