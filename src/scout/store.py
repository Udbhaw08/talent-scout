"""SQLite-backed LangGraph Store + run history (stdlib sqlite3, zero extra deps)."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from langgraph.store.memory import InMemoryStore


class SqliteStore(InMemoryStore):
    """InMemoryStore backed by SQLite so preferences and past briefs survive restarts."""

    def __init__(self, db_path: str | Path = ".scout_memory.db"):
        super().__init__()
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS store_kv "
            "(ns TEXT NOT NULL, k TEXT NOT NULL, val TEXT NOT NULL, PRIMARY KEY (ns, k))"
        )
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS runs ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "created_at TEXT NOT NULL, "
            "user_id TEXT NOT NULL, "
            "thread_id TEXT NOT NULL, "
            "request TEXT NOT NULL, "
            "brief_json TEXT NOT NULL)"
        )
        self._conn.commit()
        for ns_json, key, val_json in self._conn.execute("SELECT ns, k, val FROM store_kv"):
            super().put(tuple(json.loads(ns_json)), key, json.loads(val_json))

    def put(self, namespace, key, value, index=None, *, ttl=None):
        super().put(namespace, key, value, index=index, ttl=ttl)
        ns_json = json.dumps(list(namespace))
        if value is None:
            self._conn.execute("DELETE FROM store_kv WHERE ns = ? AND k = ?", (ns_json, key))
        else:
            self._conn.execute(
                "INSERT OR REPLACE INTO store_kv (ns, k, val) VALUES (?, ?, ?)",
                (ns_json, key, json.dumps(value)),
            )
        self._conn.commit()

    def delete(self, namespace, key):
        super().delete(namespace, key)
        self._conn.execute(
            "DELETE FROM store_kv WHERE ns = ? AND k = ?",
            (json.dumps(list(namespace)), key),
        )
        self._conn.commit()

    def save_run(self, request: str, thread_id: str, user_id: str, brief_dict: dict) -> int:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        cur = self._conn.execute(
            "INSERT INTO runs (created_at, user_id, thread_id, request, brief_json) VALUES (?, ?, ?, ?, ?)",
            (ts, user_id, thread_id, request, json.dumps(brief_dict)),
        )
        self._conn.commit()
        return cur.lastrowid

    def list_runs(self, limit: int = 15) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, created_at, user_id, request, brief_json FROM runs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {"id": r[0], "created_at": r[1], "user_id": r[2], "request": r[3], "brief": json.loads(r[4])}
            for r in rows
        ]
