from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings


class DownloadAgent:
    """Size-gated downloads. Large artifacts return a link instead of fetching."""

    def __init__(self) -> None:
        self.root = Path(settings.download_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_bytes = settings.max_auto_download_bytes

    async def fetch(self, item: dict[str, Any], confirm_large: bool = False) -> dict[str, Any]:
        source = item.get("source")
        if source == "github":
            return await self._github(item, confirm_large)
        if source == "huggingface":
            return await self._huggingface(item, confirm_large)
        return {"ok": False, "error": "Bilinmeyen kaynak", "url": item.get("url")}

    async def _github(self, item: dict[str, Any], confirm_large: bool) -> dict[str, Any]:
        size_bytes = int(item.get("size_kb") or 0) * 1024
        url = item.get("zip_url") or item.get("url")
        if size_bytes and size_bytes > self.max_bytes and not confirm_large:
            return {
                "ok": False,
                "skipped": True,
                "reason": "large",
                "size_bytes": size_bytes,
                "max_bytes": self.max_bytes,
                "url": url,
                "clone_url": item.get("clone_url"),
                "message": (
                    f"Repo yaklaşık {size_bytes / 1_048_576:.1f} MB. "
                    "Otomatik indirme sınırının üzerinde. Link veya git clone kullanın, "
                    "ya da confirm_large=true gönderin."
                ),
            }
        dest_dir = self._safe_dir("github", item.get("id") or "repo")
        zip_path = dest_dir.with_suffix(".zip")
        if item.get("clone_url") and shutil.which("git"):
            try:
                dest_dir.mkdir(parents=True, exist_ok=True)
                if any(dest_dir.iterdir()):
                    return {"ok": True, "path": str(dest_dir), "method": "exists"}
                subprocess.run(
                    ["git", "clone", "--depth", "1", item["clone_url"], str(dest_dir)],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                packed = self._zip_dir(dest_dir, zip_path)
                return {
                    "ok": True,
                    "path": str(dest_dir),
                    "zip": str(packed),
                    "method": "git-clone",
                    "url": item.get("url"),
                }
            except Exception as exc:
                # fall through to zipball
                last_err = str(exc)
        else:
            last_err = ""
        try:
            zipball = item.get("api_zipball") or url
            await self._http_download(zipball, zip_path)
            return {
                "ok": True,
                "path": str(zip_path),
                "zip": str(zip_path),
                "method": "zipball",
                "url": item.get("url"),
            }
        except Exception as exc:
            return {
                "ok": False,
                "error": str(exc),
                "previous": last_err,
                "url": url,
            }

    async def _huggingface(self, item: dict[str, Any], confirm_large: bool) -> dict[str, Any]:
        model_id = item.get("id")
        url = item.get("url")
        if item.get("gated") and not settings.hf_token:
            return {
                "ok": False,
                "skipped": True,
                "reason": "gated",
                "url": url,
                "message": "Gated model. HF_TOKEN ve lisans onayı gerekir. Link verildi.",
            }
        if item.get("kind") == "model" and not confirm_large:
            # Full model snapshots are often multi-GB. Default: do not pull weights.
            return {
                "ok": False,
                "skipped": True,
                "reason": "weights-large",
                "url": url,
                "ollama_hint": item.get("ollama_hint"),
                "message": (
                    "Hugging Face model ağırlıkları genelde onlarca GB olur. "
                    "Otomatik indirme kapalı. Sayfa linki ve varsa Ollama komutu verildi. "
                    "Kart README / config gibi küçük dosyaları çekmek için confirm_large=true "
                    "ve files=readme gönderin."
                ),
            }
        dest = self._safe_dir("huggingface", model_id or "model")
        dest.mkdir(parents=True, exist_ok=True)
        try:
            from huggingface_hub import snapshot_download

            allow = ["README.md", "readme.md", "*.json", "*.txt", "*.md", "config.json"]
            path = snapshot_download(
                repo_id=model_id,
                local_dir=str(dest),
                token=settings.hf_token or None,
                allow_patterns=None if confirm_large else allow,
                max_workers=4,
            )
            zip_path = dest.with_suffix(".zip")
            packed = self._zip_dir(Path(path), zip_path)
            return {
                "ok": True,
                "path": path,
                "zip": str(packed),
                "method": "hf-snapshot",
                "url": url,
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc), "url": url}

    async def _http_download(self, url: str, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        headers = {"User-Agent": "AramaAjan/1.0"}
        if settings.github_token and "github" in urlparse(url).netloc:
            headers["Authorization"] = f"Bearer {settings.github_token}"
            headers["Accept"] = "application/vnd.github+json"
        async with httpx.AsyncClient(timeout=180.0, follow_redirects=True) as client:
            async with client.stream("GET", url, headers=headers) as resp:
                resp.raise_for_status()
                written = 0
                with dest.open("wb") as fh:
                    async for chunk in resp.aiter_bytes(1024 * 64):
                        written += len(chunk)
                        if written > self.max_bytes * 8:
                            fh.close()
                            dest.unlink(missing_ok=True)
                            raise RuntimeError("İndirme güvenlik tavanını aştı, iptal edildi.")
                        fh.write(chunk)

    def _safe_dir(self, source: str, ident: str) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in ident)[:80]
        return self.root / source / safe

    @staticmethod
    def _zip_dir(src: Path, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if src.is_file():
                zf.write(src, src.name)
                return dest
            for file in src.rglob("*"):
                if file.is_file() and ".git" not in file.parts:
                    zf.write(file, file.relative_to(src.parent))
        return dest
