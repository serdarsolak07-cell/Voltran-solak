from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from app.agents.hardware import recommend_quant
from app.agents.inspect import InspectAgent
from app.config import settings
from app.llm.gpu import LOCK
from app.llm.router import LLMRouter

SAFE_NAMES = {
    "readme.md",
    "readme",
    "license",
    "license.md",
    "licence",
    "config.json",
    "tokenizer_config.json",
    "generation_config.json",
    "adapter_config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "requirements.txt",
    "pyproject.toml",
    "environment.yml",
    "train.py",
    "finetune.py",
    "lora.py",
    "qlora.py",
}
SKIP_EXT = {
    ".safetensors",
    ".bin",
    ".pt",
    ".pth",
    ".ckpt",
    ".gguf",
    ".ggml",
    ".onnx",
    ".npz",
    ".arrow",
    ".parquet",
    ".tar",
    ".gz",
    ".zip",
    ".7z",
}


class TrainingPackAgent:
    """Prepare a study/training *folder*. Never launches training.

    Default: README + small configs + notes.md.
    Weights / datasets stay out unless confirm_weights=True.
    Vision summarize only if VRAM >= vram_vision_min_gb (16 GB door).
    """

    def __init__(self, router: LLMRouter, inspector: InspectAgent | None = None) -> None:
        self.router = router
        self.inspector = inspector or InspectAgent()
        self.root = Path(settings.training_dir)
        self.root.mkdir(parents=True, exist_ok=True)

    async def build(
        self,
        item: dict[str, Any],
        *,
        model_ref: str | None = None,
        summarize: bool = True,
        confirm_weights: bool = False,
    ) -> dict[str, Any]:
        slug = self._slug(item.get("id") or item.get("title") or "pack")
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        folder = self.root / f"{stamp}_{slug}"[:80]
        sources = folder / "sources"
        sources.mkdir(parents=True, exist_ok=True)

        inspect = await self.inspector.inspect(item)
        saved, skipped = await self._collect(item, sources, confirm_weights=confirm_weights)
        quant = inspect.get("quant") or recommend_quant(item)

        notes = self._notes(item, inspect, quant, saved, skipped, folder)
        (folder / "notes.md").write_text(notes, encoding="utf-8")
        (folder / "manifest.json").write_text(
            json.dumps(
                {
                    "item": {k: item.get(k) for k in ("source", "kind", "id", "title", "url")},
                    "saved": saved,
                    "skipped": skipped,
                    "quant": quant,
                    "ran_training": False,
                    "vram_gb": settings.vram_gb,
                    "vision_enabled": self._vision_open(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        summary = ""
        summary_error = ""
        if summarize:
            summary, summary_error = await self._summarize(notes, model_ref)
            if summary:
                with (folder / "notes.md").open("a", encoding="utf-8") as fh:
                    fh.write("\n\n## Model özeti\n\n")
                    fh.write(summary)
                    fh.write("\n")

        return {
            "ok": True,
            "path": str(folder),
            "notes": str(folder / "notes.md"),
            "saved": saved,
            "skipped": skipped,
            "summary": summary,
            "summary_error": summary_error,
            "quant": quant,
            "vision_door": self._vision_open(),
            "ran_training": False,
        }

    def list_packs(self, limit: int = 30) -> list[dict[str, Any]]:
        if not self.root.exists():
            return []
        dirs = sorted(self.root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
        out = []
        for d in dirs:
            if not d.is_dir():
                continue
            man = d / "manifest.json"
            meta: dict[str, Any] = {"path": str(d), "name": d.name}
            if man.exists():
                try:
                    meta.update(json.loads(man.read_text(encoding="utf-8")))
                except Exception:
                    pass
            out.append(meta)
            if len(out) >= limit:
                break
        return out

    async def _collect(
        self,
        item: dict[str, Any],
        dest: Path,
        confirm_weights: bool,
    ) -> tuple[list[str], list[str]]:
        saved: list[str] = []
        skipped: list[str] = []
        source = item.get("source")
        cap = settings.max_auto_download_bytes if not confirm_weights else settings.max_auto_download_bytes * 8

        candidates: list[tuple[str, str]] = []
        if source == "huggingface" and item.get("id"):
            mid = item["id"]
            for name in (
                "README.md",
                "config.json",
                "adapter_config.json",
                "tokenizer_config.json",
                "generation_config.json",
                "LICENSE",
            ):
                candidates.append((f"https://huggingface.co/{mid}/raw/main/{name}", name))
        elif source in {"github", "gitlab"} and item.get("id"):
            ident = str(item["id"])
            if source == "github" and "/" in ident:
                owner, repo = ident.split("/", 1)
                base = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD"
                for name in ("README.md", "requirements.txt", "pyproject.toml", "train.py", "LICENSE"):
                    candidates.append((f"{base}/{name}", name))
        elif item.get("url"):
            (dest / "source_url.txt").write_text(str(item["url"]), encoding="utf-8")
            saved.append("source_url.txt")

        async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
            for url, name in candidates:
                if Path(name).suffix.lower() in SKIP_EXT and not confirm_weights:
                    skipped.append(f"{name} (ağırlık/veri, onaysız)")
                    continue
                try:
                    resp = await client.get(url)
                    if resp.status_code >= 400:
                        continue
                    data = resp.content
                    if len(data) > cap:
                        skipped.append(f"{name} ({len(data)} byte, tavan aşıldı)")
                        continue
                    path = dest / name
                    path.write_bytes(data)
                    saved.append(name)
                except Exception:
                    continue
        return saved, skipped

    async def _summarize(self, notes: str, model_ref: str | None) -> tuple[str, str]:
        prompt = (
            "Aşağıdaki eğitim klasörü notlarını kısa Türkçe özetle. "
            "Nasıl fine-tune edileceğini adım adım uydurma. "
            "Sadece dosyada olanı söyle.\n\n"
            + notes[:6000]
        )
        messages = [{"role": "user", "content": prompt}]
        provider = "deepseek"
        if model_ref and str(model_ref).startswith("ollama"):
            provider = "ollama"

        async def collect() -> tuple[str, str]:
            chunks: list[str] = []
            err = ""
            async for ev in self.router.stream(model_ref, messages):
                if ev.get("type") == "token":
                    chunks.append(ev["text"])
                elif ev.get("type") == "error":
                    err = ev.get("text") or ""
            return "".join(chunks).strip(), err

        try:
            if provider == "ollama":
                async with LOCK:
                    return await collect()
            return await collect()
        except Exception as exc:
            return "", str(exc)

    @staticmethod
    def _vision_open() -> bool:
        return settings.vram_gb >= settings.vram_vision_min_gb and bool(settings.vision_model)

    @staticmethod
    def _slug(text: str) -> str:
        s = re.sub(r"[^a-zA-Z0-9._-]+", "_", text).strip("_")
        return s[:50] or "pack"

    @staticmethod
    def _notes(
        item: dict[str, Any],
        inspect: dict[str, Any],
        quant: dict[str, Any],
        saved: list[str],
        skipped: list[str],
        folder: Path,
    ) -> str:
        feats = "\n".join(f"- {f}" for f in (inspect.get("features") or []))
        return (
            f"# {item.get('title') or item.get('id')}\n\n"
            f"- kaynak: {item.get('source')}\n"
            f"- url: {item.get('url')}\n"
            f"- klasör: `{folder}`\n"
            f"- eğitim çalıştırıldı mı: hayır\n\n"
            f"## Özellikler\n\n{feats or '- (yok)'}\n\n"
            f"## Quant / VRAM\n\n"
            f"- {quant.get('note')}\n"
            f"- önerilen: {quant.get('quant')}\n\n"
            f"## İnen dosyalar\n\n"
            + ("\n".join(f"- `{n}`" for n in saved) or "- yok")
            + "\n\n## Atlanan\n\n"
            + ("\n".join(f"- {n}" for n in skipped) or "- yok")
            + "\n\n## Özet kartı\n\n"
            + (inspect.get("summary") or "")[:800]
            + "\n"
        )
