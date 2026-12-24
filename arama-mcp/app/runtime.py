from __future__ import annotations

from app.config import settings
from app.graph.workflow import SearchGraph
from app.llm.router import LLMRouter
from app.store.db import Store

store = Store(settings.data_dir / "arama.db")
router = LLMRouter()
graph = SearchGraph(store, router)
