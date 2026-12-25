from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class GitHubAgent:
    BASE = "https://api.github.com"

    def __init__(self) -> None:
        self.token = settings.github_token

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "AramaAjan/1.1",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def search_repos(
        self,
        query: str,
        language: str = "",
        limit: int = 8,
        min_stars: int = 0,
        sort: str = "stars",
        page: int = 1,
    ) -> list[dict[str, Any]]:
        q = query.strip()
        if language and "language:" not in q.lower():
            q = f"{q} language:{language}"
        if min_stars > 0 and "stars:" not in q.lower():
            q = f"{q} stars:>={min_stars}"
        elif min_stars <= 0 and "stars:" not in q.lower():
            q = f"{q} stars:>1"
        params = {
            "q": q,
            "sort": sort,
            "order": "desc",
            "per_page": min(limit, 30),
            "page": max(1, page),
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/search/repositories", headers=self._headers(), params=params)
            if resp.status_code in {403, 429}:
                return [
                    {
                        "source": "github",
                        "kind": "error",
                        "title": "GitHub kota sınırı",
                        "url": "https://github.com/search?q=" + query,
                        "summary": "Anonim kota doldu. .env içine GITHUB_TOKEN ekleyin.",
                    }
                ]
            resp.raise_for_status()
            items = resp.json().get("items") or []
        results = []
        for repo in items:
            results.append(
                {
                    "source": "github",
                    "kind": "repo",
                    "id": repo.get("full_name"),
                    "title": repo.get("full_name"),
                    "url": repo.get("html_url"),
                    "clone_url": repo.get("clone_url"),
                    "zip_url": f"{repo.get('html_url')}/archive/refs/heads/{repo.get('default_branch') or 'main'}.zip",
                    "api_zipball": repo.get("archive_url", "").replace("{archive_format}{/ref}", "zipball"),
                    "summary": repo.get("description") or "",
                    "stars": repo.get("stargazers_count") or 0,
                    "forks": repo.get("forks_count") or 0,
                    "language": repo.get("language"),
                    "license": ((repo.get("license") or {}) or {}).get("spdx_id"),
                    "updated_at": repo.get("updated_at"),
                    "size_kb": repo.get("size") or 0,
                    "downloadable": True,
                }
            )
        return results
