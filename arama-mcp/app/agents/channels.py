from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from typing import Any
from urllib.parse import quote

import httpx

from app.agents.github import GitHubAgent
from app.agents.huggingface import HuggingFaceAgent

UA = "AramaAjan/1.1 (personal research tool)"
TIMEOUT = 20.0


STOPWORDS = {
    "the", "and", "for", "with", "model", "models", "code", "example",
    "examples", "training", "ornek", "ornekleri", "bul", "ara", "istiyorum",
}

HF_TASKS = {
    "text-generation", "text2text-generation", "text-classification",
    "token-classification", "question-answering", "summarization",
    "translation", "feature-extraction", "sentence-similarity",
    "image-classification", "object-detection", "image-segmentation",
    "text-to-image", "image-to-text", "image-text-to-text",
    "automatic-speech-recognition", "text-to-speech", "audio-classification",
    "reinforcement-learning", "tabular-classification", "fill-mask",
    "zero-shot-classification", "visual-question-answering",
}


@dataclass
class SearchQuery:
    query: str
    github_query: str = ""
    hf_query: str = ""
    language: str = ""
    task: str = ""
    limit: int = 6
    min_stars: int = 0
    deep: bool = False
    original: str = ""  # kullanıcının yazdığı ham metin (genel web araması için)

    def fallbacks(self) -> list[str]:
        """Shorter variants, most specific first: APIs AND every word, so long
        intents return nothing and need a narrower retry."""
        tokens: list[str] = []
        for source in (self.hf_query, self.github_query, self.query):
            for token in re.split(r"\W+", (source or "").lower()):
                if len(token) > 2 and token not in STOPWORDS and token not in tokens:
                    tokens.append(token)
        chain = []
        if len(tokens) >= 2:
            chain.append(" ".join(tokens[:2]))
        if tokens:
            chain.append(tokens[0])
        return [c for c in dict.fromkeys(chain) if c and c != self.query.strip()]


@dataclass(frozen=True)
class Channel:
    id: str
    label: str
    kind: str
    description: str
    group: str
    default: bool = True


CHANNELS: tuple[Channel, ...] = (
    Channel("github", "GitHub", "repo", "Depo ve kod araması (yıldız sıralı)", "Kod"),
    Channel("huggingface", "Hugging Face", "model", "Model kartları, GGUF ve LoRA adaptörleri", "Model"),
    Channel("hf_datasets", "HF Dataset", "dataset", "Hugging Face veri kümeleri", "Model"),
    Channel("hf_spaces", "HF Spaces", "space", "Çalışan demo uygulamaları", "Model"),
    Channel("ollama_lib", "Ollama Kütüphanesi", "model", "ollama pull ile çekilebilen modeller", "Model"),
    Channel("dockerhub", "Docker Hub", "image", "Konteyner imajları: Ollama, vLLM, araçlar", "Kod"),
    Channel("openrouter", "OpenRouter", "model", "API üzerinden erişilen LLM kataloğu", "Model"),
    Channel("gitlab", "GitLab", "repo", "GitLab projeleri", "Kod", True),
    Channel("codeberg", "Codeberg", "repo", "Açık kaynak alternatif depo", "Kod", False),
    Channel("npm", "npm", "package", "JavaScript paketleri", "Kod"),
    Channel("crates", "crates.io", "package", "Rust paketleri", "Kod"),
    Channel("stackoverflow", "Stack Overflow", "qa", "Sorulan sorular ve çözümler", "Topluluk"),
    Channel("arxiv", "arXiv", "paper", "Ön baskı makaleler", "Akademik"),
    Channel("openalex", "OpenAlex", "paper", "Atıf verisiyle akademik çalışmalar", "Akademik"),
    Channel("zenodo", "Zenodo", "dataset", "Araştırma veri setleri ve teknik yayınlar", "Akademik"),
    Channel("wikipedia", "Wikipedia", "docs", "Ansiklopedik arka plan", "Bilgi"),
    Channel("hackernews", "Hacker News", "community", "Teknik topluluk tartışmaları", "Topluluk", False),
    Channel("searxng", "Web (SearXNG)", "web", "Genel web araması: yerel SearXNG (127.0.0.1:18080)", "Web"),
    Channel("guncel", "Güncel (hava/haber/fiyat)", "fresh", "Hava: Open-Meteo · Haber: Google News RSS + SearXNG haber (son 1 gün) · Fiyat: CoinGecko, ECB kuru, taze web", "Web"),
)

WEIGHTS: dict[str, float] = {
    "huggingface": 1.30,
    "github": 1.15,
    "hf_spaces": 0.95,
    "hf_datasets": 1.00,
    "ollama_lib": 1.10,
    "openrouter": 1.00,
    "dockerhub": 0.75,
    "gitlab": 0.85,
    "codeberg": 0.65,
    "npm": 0.85,
    "crates": 0.85,
    "stackoverflow": 1.00,
    "arxiv": 0.95,
    "openalex": 0.75,
    "zenodo": 0.80,
    "wikipedia": 0.50,
    "hackernews": 0.60,
    "custom": 0.90,
    "searxng": 1.05,
    "guncel": 1.10,
    "openmeteo": 1.20,
    "gnews": 1.05,
    "searxng_news": 1.05,
    "fiyat": 1.20,
    "fiyat_web": 1.00,
}

ATOM = "{http://www.w3.org/2005/Atom}"


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True, headers={"User-Agent": UA})


def channel_catalog() -> list[dict[str, Any]]:
    return [
        {
            "id": c.id,
            "label": c.label,
            "kind": c.kind,
            "description": c.description,
            "group": c.group,
            "default": c.default,
            "weight": WEIGHTS.get(c.id, 0.8),
        }
        for c in CHANNELS
    ]


def channel_ids() -> list[str]:
    return [c.id for c in CHANNELS]


def channel_defaults() -> dict[str, bool]:
    return {c.id: c.default for c in CHANNELS}


class ChannelRegistry:
    """Every search surface behind one id: built-in APIs plus tolerant fallbacks."""

    def __init__(self) -> None:
        self.github = GitHubAgent()
        self.hf = HuggingFaceAgent()

    def enabled(self, source_map: dict[str, bool]) -> list[Channel]:
        return [c for c in CHANNELS if source_map.get(c.id, c.default)]

    async def search_one(self, channel_id: str, q: SearchQuery) -> list[dict[str, Any]]:
        if channel_id == "guncel":
            # Taze kaynaklar yalnizca hava/haber/fiyat sorgularinda sonuc dondurur.
            from app import fresh

            text = (getattr(q, "original", "") or q.query or "").strip()
            kind = fresh.classify(text) or fresh.classify(q.query or "")
            if not kind:
                return []
            items = await fresh.fetch(kind, text)
            for item in items:
                item.setdefault("fresh_kind", kind)
            return items
        if channel_id == "searxng":
            # Genel web: sorgunun kısaltılmış yedekleriyle tekrar arama yapma.
            items = await self._ch_searxng(q)
            for item in items:
                item.setdefault("source", "searxng")
            return items
        handler = getattr(self, f"_ch_{channel_id}", None)
        if handler is None or not (q.query or "").strip():
            return []
        items = await handler(q)
        if not items:
            for fallback in q.fallbacks():
                alt = replace(q, query=fallback, github_query=fallback, hf_query=fallback, deep=False)
                items = await handler(alt)
                if items:
                    break
        for item in items:
            item.setdefault("source", channel_id)
        return [i for i in items if i.get("kind") != "error"]

    # ---- genel web ------------------------------------------------------
    async def _ch_searxng(self, q: SearchQuery) -> list[dict[str, Any]]:
        """Yerel SearXNG JSON API. SearXNG kapalıysa/hata verirse sessizce boş döner."""
        import os

        base = os.environ.get("ARAMA_SEARXNG_URL", "http://127.0.0.1:18080").rstrip("/")
        query = (getattr(q, "original", "") or q.query or "").strip()
        if not query:
            return []
        params: dict[str, Any] = {"q": query, "format": "json"}
        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": UA}) as client:
                resp = await client.get(f"{base}/search", params=params)
                if resp.status_code != 200:
                    return []
                data = resp.json()
        except Exception:
            return []
        out: list[dict[str, Any]] = []
        limit = max(q.limit, 10)
        for rank, r in enumerate(data.get("results") or []):
            url = str(r.get("url") or "").strip()
            title = html.unescape(str(r.get("title") or "")).strip()
            if not url or not title:
                continue
            engines = r.get("engines") or ([r.get("engine")] if r.get("engine") else [])
            out.append(
                {
                    "id": url,
                    "title": title[:200],
                    "url": url,
                    "summary": html.unescape(re.sub(r"<[^>]+>", "", str(r.get("content") or "")))[:320],
                    "source": "searxng",
                    "source_label": "Web",
                    "kind": "web",
                    "engine": ", ".join(str(e) for e in engines[:3]),
                    "web_rank": rank,
                    "downloadable": False,
                }
            )
            if len(out) >= limit:
                break
        return out

    # ---- code hosts -----------------------------------------------------
    async def _ch_github(self, q: SearchQuery) -> list[dict[str, Any]]:
        query = q.github_query or q.query
        results = await self.github.search_repos(
            query,
            language=q.language,
            limit=q.limit,
            min_stars=q.min_stars,
        )
        if q.deep:
            for page in (2, 3):
                more = await self.github.search_repos(
                    query,
                    language=q.language,
                    limit=q.limit,
                    min_stars=q.min_stars,
                    page=page,
                )
                if not more:
                    break
                results.extend(more)
        return results

    async def _ch_gitlab(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {
            "search": q.query,
            "order_by": "star_count",
            "sort": "desc",
            "simple": "true",
            "per_page": q.limit,
        }
        async with _client() as client:
            resp = await client.get("https://gitlab.com/api/v4/projects", params=params)
            if resp.status_code >= 400:
                return []
            items = resp.json()
        return [
            {
                "source": "gitlab",
                "kind": "repo",
                "id": p.get("path_with_namespace"),
                "title": p.get("path_with_namespace"),
                "url": p.get("web_url"),
                "summary": p.get("description") or "",
                "stars": p.get("star_count") or 0,
                "clone_url": p.get("http_url_to_repo"),
                "downloadable": True,
            }
            for p in items[: q.limit]
        ]

    async def _ch_codeberg(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"q": q.query, "sort": "stars", "order": "desc", "limit": q.limit}
        async with _client() as client:
            resp = await client.get("https://codeberg.org/api/v1/repos/search", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        repos = data.get("data") if isinstance(data, dict) else data
        return [
            {
                "source": "codeberg",
                "kind": "repo",
                "id": p.get("full_name"),
                "title": p.get("full_name"),
                "url": p.get("html_url") or f"https://codeberg.org/{p.get('full_name')}",
                "summary": p.get("description") or "",
                "stars": p.get("stars_count") or 0,
                "clone_url": p.get("clone_url"),
                "downloadable": True,
            }
            for p in (repos or [])[: q.limit]
        ]

    # ---- model hubs -----------------------------------------------------
    async def _ch_huggingface(self, q: SearchQuery) -> list[dict[str, Any]]:
        query = q.hf_query or q.query
        task = q.task if q.task in HF_TASKS else ""
        results = await self.hf.search_models(query, limit=q.limit, task=task)
        if q.deep:
            for sort in ("likes", "lastModified"):
                more = await self.hf.search_models(query, limit=q.limit, sort=sort, task=task)
                seen = {r.get("id") for r in results}
                results.extend([m for m in more if m.get("id") not in seen])
        return results

    async def _ch_hf_datasets(self, q: SearchQuery) -> list[dict[str, Any]]:
        return await self.hf.search_datasets(q.hf_query or q.query, limit=q.limit)

    async def _ch_hf_spaces(self, q: SearchQuery) -> list[dict[str, Any]]:
        return await self.hf.search_spaces(q.hf_query or q.query, limit=q.limit)

    async def _ch_ollama_lib(self, q: SearchQuery) -> list[dict[str, Any]]:
        items: list[Any] = []
        text = ""
        async with _client() as client:
            try:
                resp = await client.get("https://ollama.com/api/search", params={"q": q.query})
                if resp.status_code < 400:
                    data = resp.json()
                    items = data.get("models") or data.get("results") or []
                    if isinstance(data, list):
                        items = data
            except Exception:
                items = []
            if not items:
                page = await client.get(f"https://ollama.com/search?q={quote(q.query)}")
                text = page.text if page.status_code < 400 else ""
        if items:
            out = []
            for m in items[: q.limit]:
                name = m.get("name") or m.get("model") or m.get("id")
                if not name:
                    continue
                out.append(
                    {
                        "source": "ollama_lib",
                        "kind": "model",
                        "id": name,
                        "title": name,
                        "url": f"https://ollama.com/library/{name.split(':')[0]}",
                        "summary": (m.get("description") or "")[:240],
                        "ollama_hint": f"ollama pull {name}",
                        "downloads": m.get("pulls") or m.get("downloads") or 0,
                    }
                )
            return out
        slugs: list[str] = []
        for slug in re.findall(r'href="/library/([a-zA-Z0-9._:-]+)"', text):
            base = slug.split(":")[0]
            if base not in slugs:
                slugs.append(base)
            if len(slugs) >= q.limit:
                break
        return [
            {
                "source": "ollama_lib",
                "kind": "model",
                "id": s,
                "title": s,
                "url": f"https://ollama.com/library/{s}",
                "summary": "Ollama kütüphane modeli",
                "ollama_hint": f"ollama pull {s}",
            }
            for s in slugs
        ]

    async def _ch_dockerhub(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"query": q.query, "page_size": q.limit}
        async with _client() as client:
            resp = await client.get("https://hub.docker.com/v2/search/repositories/", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        return [
            {
                "source": "dockerhub",
                "kind": "image",
                "id": r.get("repo_name"),
                "title": r.get("repo_name"),
                "url": f"https://hub.docker.com/r/{r.get('repo_name')}",
                "summary": (r.get("short_description") or "")[:240],
                "stars": r.get("star_count") or 0,
                "downloads": r.get("pull_count") or 0,
                "downloadable": False,
            }
            for r in (data.get("results") or [])[: q.limit]
            if r.get("repo_name")
        ]

    async def _ch_openrouter(self, q: SearchQuery) -> list[dict[str, Any]]:
        async with _client() as client:
            resp = await client.get("https://openrouter.ai/api/v1/models")
            if resp.status_code >= 400:
                return []
            data = resp.json()
        tokens = [t for t in re.split(r"\W+", q.query.lower()) if len(t) > 2]
        scored: list[tuple[float, dict[str, Any]]] = []
        for m in data.get("data") or []:
            mid = m.get("id") or ""
            if mid.endswith((":batch", ":free", ":extended", ":thinking")):
                continue
            blob = f"{mid} {m.get('name') or ''} {m.get('description') or ''}".lower()
            hits = sum(1 for t in tokens if t in blob)
            if tokens and hits == 0:
                continue
            pricing = m.get("pricing") or {}
            try:
                prompt_price = float(pricing.get("prompt") or 0) * 1_000_000
            except (TypeError, ValueError):
                prompt_price = 0.0
            scored.append(
                (
                    hits,
                    {
                        "source": "openrouter",
                        "kind": "model",
                        "id": mid,
                        "title": m.get("name") or mid,
                        "url": f"https://openrouter.ai/{mid}",
                        "summary": (
                            f"Bağlam {int(m.get('context_length') or 0):,} token · "
                            f"${prompt_price:.2f} / 1M girdi"
                        ),
                        "downloads": int(m.get("context_length") or 0),
                        "tags": [t for t in (m.get("architecture") or {}).get("input_modalities", [])][:6],
                    },
                )
            )
        scored.sort(key=lambda x: (-x[0], -(x[1].get("downloads") or 0)))
        return [item for _, item in scored[: q.limit]]

    # ---- packages and Q&A -----------------------------------------------
    async def _ch_npm(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"text": q.query, "size": q.limit}
        async with _client() as client:
            resp = await client.get("https://registry.npmjs.org/-/v1/search", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        out = []
        for obj in data.get("objects") or []:
            pkg = obj.get("package") or {}
            name = pkg.get("name")
            if not name:
                continue
            links = pkg.get("links") or {}
            out.append(
                {
                    "source": "npm",
                    "kind": "package",
                    "id": name,
                    "title": name,
                    "url": links.get("npm") or f"https://www.npmjs.com/package/{name}",
                    "summary": (pkg.get("description") or "")[:240],
                    "version": pkg.get("version"),
                    "score": round(float((obj.get("score") or {}).get("final") or 0) * 100, 1),
                    "downloadable": False,
                }
            )
        return out

    async def _ch_crates(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"q": q.query, "per_page": q.limit}
        async with _client() as client:
            resp = await client.get("https://crates.io/api/v1/crates", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        return [
            {
                "source": "crates",
                "kind": "package",
                "id": c.get("name"),
                "title": c.get("name"),
                "url": f"https://crates.io/crates/{c.get('name')}",
                "summary": (c.get("description") or "")[:240],
                "downloads": c.get("downloads") or 0,
                "version": c.get("max_version"),
                "downloadable": False,
            }
            for c in (data.get("crates") or [])[: q.limit]
        ]

    async def _ch_stackoverflow(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {
            "order": "desc",
            "sort": "relevance",
            "q": q.query,
            "site": "stackoverflow",
            "pagesize": q.limit,
        }
        async with _client() as client:
            resp = await client.get("https://api.stackexchange.com/2.3/search/advanced", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        out = []
        for it in data.get("items") or []:
            out.append(
                {
                    "source": "stackoverflow",
                    "kind": "qa",
                    "id": str(it.get("question_id")),
                    "title": html.unescape(it.get("title") or ""),
                    "url": it.get("link"),
                    "summary": (
                        f"{it.get('score') or 0} puan · {it.get('answer_count') or 0} yanıt"
                        + (" · kabul edilmiş yanıt var" if it.get("is_answered") else "")
                    ),
                    "stars": it.get("score") or 0,
                    "tags": (it.get("tags") or [])[:6],
                    "downloadable": False,
                }
            )
        return out

    # ---- papers and knowledge -------------------------------------------
    async def _ch_arxiv(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"search_query": f"all:{q.query}", "start": 0, "max_results": q.limit}
        async with _client() as client:
            resp = await client.get("http://export.arxiv.org/api/query", params=params)
            if resp.status_code >= 400:
                return []
            raw = resp.text
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            return []
        out = []
        for entry in root.findall(f"{ATOM}entry"):
            title = (entry.findtext(f"{ATOM}title") or "").strip()
            link = (entry.findtext(f"{ATOM}id") or "").strip()
            summary = re.sub(r"\s+", " ", (entry.findtext(f"{ATOM}summary") or "").strip())
            published = (entry.findtext(f"{ATOM}published") or "")[:10]
            authors = [
                (a.findtext(f"{ATOM}name") or "").strip()
                for a in entry.findall(f"{ATOM}author")[:3]
            ]
            if not title or not link:
                continue
            out.append(
                {
                    "source": "arxiv",
                    "kind": "paper",
                    "id": link.rsplit("/", 1)[-1],
                    "title": re.sub(r"\s+", " ", title),
                    "url": link,
                    "summary": summary[:320],
                    "authors": authors,
                    "published": published,
                    "downloadable": False,
                }
            )
        return out

    async def _ch_openalex(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"search": q.query, "per-page": q.limit}
        async with _client() as client:
            resp = await client.get("https://api.openalex.org/works", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        out = []
        for w in data.get("results") or []:
            title = w.get("display_name") or w.get("title")
            if not title:
                continue
            location = (w.get("primary_location") or {})
            url = w.get("doi") or location.get("landing_page_url") or w.get("id")
            out.append(
                {
                    "source": "openalex",
                    "kind": "paper",
                    "id": w.get("id"),
                    "title": title,
                    "url": url,
                    "summary": (
                        f"{w.get('publication_year') or '—'} · {w.get('cited_by_count') or 0} atıf"
                    ),
                    "stars": w.get("cited_by_count") or 0,
                    "downloadable": False,
                }
            )
        return out

    async def _ch_zenodo(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"q": q.query, "size": q.limit}
        async with _client() as client:
            resp = await client.get("https://zenodo.org/api/records", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        out = []
        for hit in ((data.get("hits") or {}).get("hits")) or []:
            meta = hit.get("metadata") or {}
            title = meta.get("title")
            if not title:
                continue
            summary = re.sub(r"<[^>]+>", "", meta.get("description") or "")
            out.append(
                {
                    "source": "zenodo",
                    "kind": "dataset",
                    "id": str(hit.get("id")),
                    "title": title[:200],
                    "url": hit.get("doi_url") or f"https://zenodo.org/records/{hit.get('id')}",
                    "summary": re.sub(r"\s+", " ", summary)[:280],
                    "published": (meta.get("publication_date") or "")[:10],
                    "downloadable": False,
                }
            )
        return out

    async def _ch_wikipedia(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": q.query,
            "format": "json",
            "srlimit": q.limit,
            "utf8": 1,
        }
        out: list[dict[str, Any]] = []
        async with _client() as client:
            for lang in ("tr", "en"):
                try:
                    resp = await client.get(f"https://{lang}.wikipedia.org/w/api.php", params=params)
                    if resp.status_code >= 400:
                        continue
                    hits = ((resp.json().get("query") or {}).get("search")) or []
                except Exception:
                    continue
                for h in hits:
                    title = h.get("title") or ""
                    if not title:
                        continue
                    snippet = re.sub(r"<[^>]+>", "", h.get("snippet") or "")
                    out.append(
                        {
                            "source": "wikipedia",
                            "kind": "docs",
                            "id": f"{lang}:{title}",
                            "title": title,
                            "url": f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                            "summary": html.unescape(snippet)[:260],
                            "downloadable": False,
                        }
                    )
                if out:
                    break
        return out[: q.limit]

    async def _ch_hackernews(self, q: SearchQuery) -> list[dict[str, Any]]:
        params = {"query": q.query, "hitsPerPage": q.limit}
        async with _client() as client:
            resp = await client.get("https://hn.algolia.com/api/v1/search", params=params)
            if resp.status_code >= 400:
                return []
            data = resp.json()
        out = []
        for h in data.get("hits") or []:
            title = h.get("title") or h.get("story_title")
            if not title:
                continue
            url = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
            out.append(
                {
                    "source": "hackernews",
                    "kind": "community",
                    "id": str(h.get("objectID")),
                    "title": title,
                    "url": url,
                    "summary": f"{h.get('points') or 0} puan · {h.get('num_comments') or 0} yorum",
                    "stars": h.get("points") or 0,
                    "downloadable": False,
                }
            )
        return out
