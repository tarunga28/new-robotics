"""Bounded SQLite persistence for pick-and-place task outcomes."""

from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import threading
from typing import Any, Iterator


class TaskStoreError(RuntimeError):
    """Raised when task history cannot be persisted or read safely."""


class SQLiteTaskStore:
    """Small stdlib-only task repository; stores simulation/plan records, never commands."""

    def __init__(self, database_path: Path | str, *, max_records: int = 500) -> None:
        self.database_path = Path(database_path).expanduser().resolve()
        self.max_records = max(1, int(max_records))
        self._lock = threading.RLock()
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            with self._transaction() as connection:
                connection.execute(
                    """CREATE TABLE IF NOT EXISTS pick_place_tasks (
                        task_id TEXT PRIMARY KEY,
                        created_at TEXT NOT NULL,
                        state TEXT NOT NULL,
                        execution_mode TEXT NOT NULL,
                        record_json TEXT NOT NULL
                    )"""
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_pick_place_tasks_created_at "
                    "ON pick_place_tasks(created_at DESC)"
                )
        except (OSError, sqlite3.Error) as exc:
            raise TaskStoreError(f"Cannot initialize task database '{self.database_path}': {exc}") from exc

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def save(self, task: dict[str, Any]) -> None:
        try:
            payload = json.dumps(task, allow_nan=False, separators=(",", ":"))
            with self._lock, self._transaction() as connection:
                connection.execute(
                    """INSERT INTO pick_place_tasks(task_id, created_at, state, execution_mode, record_json)
                       VALUES (?, ?, ?, ?, ?)
                       ON CONFLICT(task_id) DO UPDATE SET
                         created_at=excluded.created_at, state=excluded.state,
                         execution_mode=excluded.execution_mode, record_json=excluded.record_json""",
                    (task["task_id"], task["created_at"], task["state"], task["execution_mode"], payload),
                )
                connection.execute(
                    """DELETE FROM pick_place_tasks WHERE task_id NOT IN (
                         SELECT task_id FROM pick_place_tasks
                         ORDER BY created_at DESC, task_id DESC LIMIT ?
                       )""",
                    (self.max_records,),
                )
        except (KeyError, TypeError, ValueError, OSError, sqlite3.Error) as exc:
            raise TaskStoreError(f"Failed to persist pick-and-place task: {exc}") from exc

    def list_recent(self, limit: int) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        try:
            with self._lock, self._transaction() as connection:
                rows = connection.execute(
                    "SELECT record_json FROM pick_place_tasks ORDER BY created_at DESC, task_id DESC LIMIT ?",
                    (min(limit, self.max_records),),
                ).fetchall()
            return [self._decode(row["record_json"]) for row in rows]
        except (OSError, sqlite3.Error) as exc:
            raise TaskStoreError(f"Failed to read pick-and-place task history: {exc}") from exc

    def get(self, task_id: str) -> dict[str, Any] | None:
        try:
            with self._lock, self._transaction() as connection:
                row = connection.execute(
                    "SELECT record_json FROM pick_place_tasks WHERE task_id = ?", (task_id,)
                ).fetchone()
            return self._decode(row["record_json"]) if row else None
        except (OSError, sqlite3.Error) as exc:
            raise TaskStoreError(f"Failed to read pick-and-place task '{task_id}': {exc}") from exc

    @staticmethod
    def _decode(payload: str) -> dict[str, Any]:
        try:
            result = json.loads(payload)
        except (TypeError, json.JSONDecodeError) as exc:
            raise TaskStoreError(f"Task database contains invalid JSON: {exc}") from exc
        if not isinstance(result, dict) or not isinstance(result.get("task_id"), str):
            raise TaskStoreError("Task database contains a record with an invalid schema")
        return result

    def health(self) -> dict[str, Any]:
        try:
            with self._lock, self._transaction() as connection:
                connection.execute("SELECT 1").fetchone()
            return {"status": "ok", "engine": "sqlite", "path": str(self.database_path)}
        except (OSError, sqlite3.Error) as exc:
            return {"status": "error", "engine": "sqlite", "error": str(exc)}
