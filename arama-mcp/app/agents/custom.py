from __future__ import annotations

import html as html_lib
import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote_plus, urljoin, urlparse

import httpx

UA = "AramaAjan/1.1 (personal research tool)"
TITLE_KEYS = ("title", "name", "full_name", "display_name", "headline", "question")
URL_KEYS = ("url", "html_url", "link", "web_url", "href", "htmlUrl", "permalink")
SUMMARY_KEYS = ("summary", "description", "snippet", "abstract", "body", "selftext", "content")


def _dig(obj: Any, path: str) -> Any:
    if not path:
        return obj
    node = obj
    for part in path.split("."):
        if part in ("", "$"):
            continue
        if isinstance(node, list):
            try:
                node = node[int(part)]
            except (ValueError, IndexError):
                return None
        elif isinstance(node, dict):
            node = node.get(part)
        else:
            return None
        if node is None:
            return None
    return node


def _first(item: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


class CustomSourceRunner:
    """Runs user-defined sources: JSON with field paths, RSS/Atom, or plain HTML links."""

    async def search(self, source: dict[str, Any], query: str, limit: int = 5) -> list[dict[str, Any]]:
        url = self._build_url(source.get("url_template") or "", query, limit)
        if not url:
            raise ValueError("URL şablonu boş")
        driver = (source.get("driver") or "json").lower()
        # SSRF koruması: iç ağ/loopback/link-local adresler ve bunlara yönlendirmeler engellenir.
        from app.ssrf import safe_get

        resp = await safe_get(url, timeout=20.0, headers={"User-Agent": UA})
        resp.raise_for_status()
        body = resp.text
        if driver == "json":
            items = self._parse_json(body, source, url, limit)
        elif driver == "rss":
            items = self._parse_feed(body, url, limit)
        else:
            items = self._parse_html(body, url, limit)
        source_id = source.get("id") or "custom"
        label = source.get("name") or "Özel kaynak"
        for item in items:
            item["source"] = f"custom:{source_id}"
            item["source_label"] = label
            item.setdefault("kind", "web")
            item.setdefault("downloadable", False)
        return items[:limit]

    @staticmethod
    def _build_url(template: str, query: str, limit: int) -> str:
        if not template:
            return ""
        encoded = quote_plus(query)
        url = (
            template.replace("{query}", encoded)
            .replace("{q}", encoded)
            .replace("{limit}", str(limit))
        )
        if not url.lower().startswith(("http://", "https://")):
            return ""
        return url

    def _parse_json(
        self,
        body: str,
        source: dict[str, Any],
        base_url: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        import json

        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON çözümlenemedi: {exc}") from exc

        items = _dig(data, source.get("items_path") or "")
        if items is None:
            items = self._guess_list(data)
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            raise ValueError("items_path bir liste bulmadı")

        out: list[dict[str, Any]] = []
        for item in items[:limit]:
            if not isinstance(item, dict):
                continue
            title = self._at(item, source.get("title_path")) or _first(item, TITLE_KEYS)
            url = self._at(item, source.get("url_path")) or _first(item, URL_KEYS)
            summary = self._at(item, source.get("summary_path")) or _first(item, SUMMARY_KEYS)
            if not title or not url:
                continue
            out.append(
                {
                    "title": str(title)[:200],
                    "url": self._absolute(str(url), base_url),
                    "summary": re.sub(r"<[^>]+>", "", str(summary))[:280],
                }
            )
        return out

    @staticmethod
    def _at(item: dict[str, Any], path: str | None) -> Any:
        if not path:
            return None
        return _dig(item, path)

    @staticmethod
    def _guess_list(data: Any) -> Any:
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("results", "items", "data", "hits", "entries", "documents"):
                value = data.get(key)
                if isinstance(value, list):
                    return value
            for value in data.values():
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    return value
        return None

    def _parse_feed(self, body: str, base_url: str, limit: int) -> list[dict[str, Any]]:
        try:
            root = ET.fromstring(body)
        except ET.ParseError as exc:
            raise ValueError(f"RSS/Atom çözümlenemedi: {exc}") from exc
        out: list[dict[str, Any]] = []
        for node in list(root.iter("item")) + list(root.iter("{http://www.w3.org/2005/Atom}entry")):
            title = (node.findtext("title") or node.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
            link = (node.findtext("link") or "").strip()
            if not link:
                for child in node.findall("link") + node.findall("{http://www.w3.org/2005/Atom}link"):
                    link = (child.get("href") or child.text or "").strip()
                    if link:
                        break
            summary = (
                node.findtext("description")
                or node.findtext("{http://www.w3.org/2005/Atom}summary")
                or ""
            )
            if not title or not link:
                continue
            out.append(
                {
                    "title": title[:200],
                    "url": self._absolute(link, base_url),
                    "summary": re.sub(r"<[^>]+>", "", summary)[:280],
                }
            )
            if len(out) >= limit:
                break
        return out

    def _parse_html(self, body: str, base_url: str, limit: int) -> list[dict[str, Any]]:
        base_host = urlparse(base_url).netloc
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for match in re.finditer(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', body, flags=re.S | re.I):
            href, inner = match.group(1), match.group(2)
            if href.startswith(("javascript:", "#", "mailto:")):
                continue
            absolute = self._absolute(href, base_url)
            if urlparse(absolute).netloc == base_host and "#" not in absolute:
                continue
            text = html_lib.unescape(re.sub(r"<[^>]+>", " ", inner))
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) < 4 or absolute in seen:
                continue
            seen.add(absolute)
            out.append({"title": text[:200], "url": absolute, "summary": ""})
            if len(out) >= limit:
                break
        return out

    @staticmethod
    def _absolute(url: str, base_url: str) -> str:
        if url.startswith(("http://", "https://")):
            return url
        return urljoin(base_url, url)
