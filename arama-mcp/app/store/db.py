from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any


class Store:
    """SQLite persistence for sessions, traces, search history, and ratings."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        try:
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False, timeout=5)
        except sqlite3.OperationalError:
            conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self) -> None:
        try:
            conn = self._connect()
            self._init_on(conn)
            conn.commit()
            conn.close()
        except sqlite3.OperationalError:
            self.db_path = Path("/tmp/arama-ajan-fallback.db")
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self._init_on(conn)
            conn.commit()
            conn.close()

    def _init_on(self, conn: sqlite3.Connection) -> None:
        conn.row_factory = sqlite3.Row
        with self._lock:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    created_at REAL,
                    updated_at REAL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    model TEXT,
                    created_at REAL
                );
                CREATE TABLE IF NOT EXISTS traces (
                    id TEXT PRIMARY KEY,
                    session_id TEXT,
                    node TEXT,
                    status TEXT,
                    payload TEXT,
                    created_at REAL
                );
                CREATE TABLE IF NOT EXISTS searches (
                    id TEXT PRIMARY KEY,
                    session_id TEXT,
                    query TEXT,
                    intent TEXT,
                    results TEXT,
                    created_at REAL
                );
                CREATE TABLE IF NOT EXISTS ratings (
                    id TEXT PRIMARY KEY,
                    search_id TEXT,
                    score INTEGER,
                    note TEXT,
                    created_at REAL
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    provider TEXT,
                    session_id TEXT,
                    kind TEXT,
                    text TEXT,
                    keywords TEXT,
                    created_at REAL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    kind TEXT,
                    status TEXT,
                    payload TEXT,
                    log TEXT,
                    created_at REAL,
                    updated_at REAL
                );
                CREATE INDEX IF NOT EXISTS idx_mem_provider ON memories(provider, created_at);
                CREATE INDEX IF NOT EXISTS idx_mem_session ON memories(session_id);
                """
            )
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS comparisons (
                    id TEXT PRIMARY KEY,
                    session_id TEXT,
                    prompt TEXT,
                    model TEXT,
                    ok INTEGER,
                    text TEXT,
                    error TEXT,
                    created_at REAL
                );
                """
            )
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
                CREATE TABLE IF NOT EXISTS custom_sources (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    driver TEXT,
                    url_template TEXT,
                    items_path TEXT,
                    title_path TEXT,
                    url_path TEXT,
                    summary_path TEXT,
                    limit_count INTEGER,
                    enabled INTEGER,
                    created_at REAL
                );
                """
            )
            self._ensure_column(conn, "sessions", "memory_lane", "TEXT")
            self._ensure_column(conn, "sessions", "tags", "TEXT")
            self._ensure_column(conn, "messages", "provider", "TEXT")

    @staticmethod
    def _ensure_column(conn: sqlite3.Connection, table: str, column: str, decl: str) -> None:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        names = {r[1] for r in rows}
        if column not in names:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    def new_session(self, title: str = "Yeni sohbet") -> str:
        sid = str(uuid.uuid4())
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (sid, title, now, now),
            )
        return sid

    def list_sessions(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, title, created_at, updated_at, memory_lane, tags FROM sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def add_message(self, session_id: str, role: str, content: str, model: str = "", provider: str = "") -> str:
        mid = str(uuid.uuid4())
        now = time.time()
        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    "INSERT INTO messages (id, session_id, role, content, model, created_at, provider) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (mid, session_id, role, content, model, now, provider),
                )
                conn.execute(
                    "UPDATE sessions SET updated_at=?, title=CASE WHEN title='Yeni sohbet' AND ?='user' THEN ? ELSE title END WHERE id=?",
                    (now, role, content[:48].replace("\n", " "), session_id),
                )
        except sqlite3.OperationalError:
            return mid
        return mid

    def session_messages(self, session_id: str, provider: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if provider:
                rows = conn.execute(
                    """
                    SELECT role, content, model, created_at, provider
                    FROM messages
                    WHERE session_id=? AND (provider=? OR provider='' OR provider IS NULL)
                    ORDER BY created_at
                    """,
                    (session_id, provider),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT role, content, model, created_at, provider FROM messages WHERE session_id=? ORDER BY created_at",
                    (session_id,),
                ).fetchall()
        return [dict(r) for r in rows]

    def set_session_lane(self, session_id: str, lane: str) -> None:
        try:
            with self._lock, self._connect() as conn:
                conn.execute("UPDATE sessions SET memory_lane=? WHERE id=?", (lane, session_id))
        except sqlite3.OperationalError:
            return

    def add_memory(self, provider: str, session_id: str, kind: str, text: str, keywords: str = "") -> str:
        mid = str(uuid.uuid4())
        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    "INSERT INTO memories (id, provider, session_id, kind, text, keywords, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (mid, provider, session_id, kind, text, keywords, time.time()),
                )
        except sqlite3.OperationalError:
            return mid
        return mid

    def list_memories(self, provider: str, exclude_session: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
        try:
            with self._lock, self._connect() as conn:
                if exclude_session:
                    rows = conn.execute(
                        """
                        SELECT id, provider, session_id, kind, text, keywords, created_at
                        FROM memories WHERE provider=? AND session_id!=?
                        ORDER BY created_at DESC LIMIT ?
                        """,
                        (provider, exclude_session, limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT id, provider, session_id, kind, text, keywords, created_at
                        FROM memories WHERE provider=?
                        ORDER BY created_at DESC LIMIT ?
                        """,
                        (provider, limit),
                    ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.OperationalError:
            return []

    def recent_memories(self, provider: str, session_id: str, limit: int = 6) -> list[dict[str, Any]]:
        try:
            with self._lock, self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT id, provider, session_id, kind, text, keywords, created_at
                    FROM memories WHERE provider=? AND session_id=?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (provider, session_id, limit),
                ).fetchall()
            return list(reversed([dict(r) for r in rows]))
        except sqlite3.OperationalError:
            return []

    def memory_count(self, provider: str, session_id: str | None = None, kind: str | None = None) -> int:
        try:
            with self._lock, self._connect() as conn:
                sql = "SELECT COUNT(*) FROM memories WHERE provider=?"
                args: list[Any] = [provider]
                if session_id:
                    sql += " AND session_id=?"
                    args.append(session_id)
                if kind:
                    sql += " AND kind=?"
                    args.append(kind)
                row = conn.execute(sql, args).fetchone()
            return int(row[0]) if row else 0
        except sqlite3.OperationalError:
            return 0

    def lane_session_count(self, lane: str) -> int:
        try:
            with self._lock, self._connect() as conn:
                row = conn.execute(
                    "SELECT COUNT(DISTINCT session_id) FROM memories WHERE provider=?",
                    (lane,),
                ).fetchone()
            return int(row[0]) if row else 0
        except sqlite3.OperationalError:
            return 0

    def upsert_job(self, job_id: str, kind: str, status: str, payload: Any, log: str = "") -> None:
        now = time.time()
        try:
            with self._lock, self._connect() as conn:
                exists = conn.execute("SELECT id FROM jobs WHERE id=?", (job_id,)).fetchone()
                blob = json.dumps(payload, ensure_ascii=False)
                if exists:
                    conn.execute(
                        "UPDATE jobs SET status=?, payload=?, log=?, updated_at=? WHERE id=?",
                        (status, blob, log[-4000:], now, job_id),
                    )
                else:
                    conn.execute(
                        "INSERT INTO jobs (id, kind, status, payload, log, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (job_id, kind, status, blob, log[-4000:], now, now),
                    )
        except sqlite3.OperationalError:
            return

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        try:
            with self._lock, self._connect() as conn:
                row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not row:
                return None
            item = dict(row)
            try:
                item["payload"] = json.loads(item["payload"])
            except Exception:
                pass
            return item
        except sqlite3.OperationalError:
            return None

    def add_trace(self, session_id: str, node: str, status: str, payload: Any) -> None:
        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    "INSERT INTO traces (id, session_id, node, status, payload, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), session_id, node, status, json.dumps(payload, ensure_ascii=False), time.time()),
                )
        except sqlite3.OperationalError:
            return

    def save_search(self, session_id: str, query: str, intent: dict, results: list) -> str:
        sid = str(uuid.uuid4())
        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    "INSERT INTO searches (id, session_id, query, intent, results, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        sid,
                        session_id,
                        query,
                        json.dumps(intent, ensure_ascii=False),
                        json.dumps(results, ensure_ascii=False),
                        time.time(),
                    ),
                )
        except sqlite3.OperationalError:
            return sid
        return sid

    def rate_search(self, search_id: str, score: int, note: str = "") -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO ratings (id, search_id, score, note, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), search_id, score, note, time.time()),
            )

    def recent_ratings(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT r.score, r.note, s.query, s.intent
                FROM ratings r JOIN searches s ON s.id = r.search_id
                ORDER BY r.created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            try:
                item["intent"] = json.loads(item["intent"])
            except Exception:
                pass
            out.append(item)
        return out

    def add_comparison(self, session_id: str, prompt: str, row: dict[str, Any]) -> str:
        cid = str(uuid.uuid4())
        try:
            with self._lock, self._connect() as conn:
                conn.execute(
                    "INSERT INTO comparisons (id, session_id, prompt, model, ok, text, error, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        cid,
                        session_id,
                        prompt,
                        row.get("model") or "",
                        1 if row.get("ok") else 0,
                        (row.get("text") or "")[:2000],
                        row.get("error") or "",
                        time.time(),
                    ),
                )
        except sqlite3.OperationalError:
            return cid
        return cid

    def list_comparisons(self, limit: int = 30) -> list[dict[str, Any]]:
        try:
            with self._lock, self._connect() as conn:
                rows = conn.execute(
                    "SELECT session_id, prompt, model, ok, text, error, created_at FROM comparisons ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.OperationalError:
            return []

    def set_session_meta(self, session_id: str, title: str | None = None, tags: str | None = None) -> None:
        try:
            with self._lock, self._connect() as conn:
                if title:
                    conn.execute("UPDATE sessions SET title=? WHERE id=?", (title[:80], session_id))
                if tags is not None:
                    conn.execute("UPDATE sessions SET tags=? WHERE id=?", (tags[:120], session_id))
        except sqlite3.OperationalError:
            return

    # ---- settings -------------------------------------------------------
    def get_settings(self) -> dict[str, Any]:
        try:
            with self._lock, self._connect() as conn:
                rows = conn.execute("SELECT key, value FROM settings").fetchall()
        except sqlite3.OperationalError:
            return {}
        out: dict[str, Any] = {}
        for row in rows:
            try:
                out[row["key"]] = json.loads(row["value"])
            except Exception:
                out[row["key"]] = row["value"]
        return out

    def save_settings(self, values: dict[str, Any]) -> None:
        try:
            with self._lock, self._connect() as conn:
                for key, value in values.items():
                    conn.execute(
                        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, json.dumps(value, ensure_ascii=False)),
                    )
        except sqlite3.OperationalError:
            return

    # ---- custom sources -------------------------------------------------
    def list_custom_sources(self) -> list[dict[str, Any]]:
        try:
            with self._lock, self._connect() as conn:
                rows = conn.execute("SELECT * FROM custom_sources ORDER BY created_at").fetchall()
        except sqlite3.OperationalError:
            return []
        return [self._source_row(dict(r)) for r in rows]

    def get_custom_source(self, source_id: str) -> dict[str, Any] | None:
        try:
            with self._lock, self._connect() as conn:
                row = conn.execute("SELECT * FROM custom_sources WHERE id=?", (source_id,)).fetchone()
        except sqlite3.OperationalError:
            return None
        return self._source_row(dict(row)) if row else None

    def upsert_custom_source(self, data: dict[str, Any]) -> dict[str, Any]:
        source_id = (data.get("id") or "").strip() or f"custom-{uuid.uuid4().hex[:8]}"
        payload = (
            source_id,
            (data.get("name") or "Özel kaynak")[:80],
            data.get("driver") or "json",
            data.get("url_template") or "",
            data.get("items_path") or "",
            data.get("title_path") or "",
            data.get("url_path") or "",
            data.get("summary_path") or "",
            int(data.get("limit") or 5),
            1 if data.get("enabled", True) else 0,
        )
        try:
            with self._lock, self._connect() as conn:
                exists = conn.execute("SELECT id FROM custom_sources WHERE id=?", (source_id,)).fetchone()
                if exists:
                    conn.execute(
                        """
                        UPDATE custom_sources SET name=?, driver=?, url_template=?, items_path=?,
                        title_path=?, url_path=?, summary_path=?, limit_count=?, enabled=? WHERE id=?
                        """,
                        payload[1:] + (source_id,),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO custom_sources
                        (id, name, driver, url_template, items_path, title_path, url_path, summary_path, limit_count, enabled, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        payload + (time.time(),),
                    )
        except sqlite3.OperationalError:
            return {"id": source_id}
        return self.get_custom_source(source_id) or {"id": source_id}

    def delete_custom_source(self, source_id: str) -> bool:
        try:
            with self._lock, self._connect() as conn:
                cur = conn.execute("DELETE FROM custom_sources WHERE id=?", (source_id,))
            return cur.rowcount > 0
        except sqlite3.OperationalError:
            return False

    @staticmethod
    def _source_row(row: dict[str, Any]) -> dict[str, Any]:
        row["enabled"] = bool(row.get("enabled"))
        row["limit"] = int(row.get("limit_count") or 5)
        row.pop("limit_count", None)
        return row
