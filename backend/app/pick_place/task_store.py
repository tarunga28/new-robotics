"""Bounded SQLite/PostgreSQL persistence for pick-and-place task outcomes."""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import threading
from typing import Any, Iterator, Protocol
from urllib.parse import urlsplit

import psycopg


class TaskStoreError(RuntimeError):
    """Raised when task history cannot be persisted or read safely."""


class TaskStore(Protocol):
    def save(self, task: dict[str, Any]) -> None: ...

    def list_recent(self, limit: int) -> list[dict[str, Any]]: ...

    def get(self, task_id: str) -> dict[str, Any] | None: ...

    def health(self) -> dict[str, Any]: ...


class _JsonTaskStore:
    """Shared bounded JSON-record behavior for the SQLite and PostgreSQL adapters."""

    _placeholder = "?"
    _engine = "database"
    _expose_database_errors = True

    def __init__(self, *, max_records: int = 500) -> None:
        if isinstance(max_records, bool) or not isinstance(max_records, int) or max_records < 1:
            raise ValueError("max_records must be a positive integer")
        self.max_records = max_records
        self._lock = threading.RLock()
        try:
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
        except (OSError, sqlite3.Error, psycopg.Error) as exc:
            self._raise_database_error("initialization", exc)

    @contextmanager
    def _transaction(self) -> Iterator[Any]:
        raise NotImplementedError

    def _raise_database_error(self, operation: str, exc: BaseException) -> None:
        if self._expose_database_errors:
            raise TaskStoreError(f"Task database {operation} failed: {exc}") from exc
        raise TaskStoreError(f"{self._engine} task database {operation} failed.") from None

    def save(self, task: dict[str, Any]) -> None:
        try:
            payload = json.dumps(task, allow_nan=False, separators=(",", ":"))
            placeholder = self._placeholder
            with self._lock, self._transaction() as connection:
                connection.execute(
                    f"""INSERT INTO pick_place_tasks(task_id, created_at, state, execution_mode, record_json)
                        VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})
                        ON CONFLICT(task_id) DO UPDATE SET
                          created_at=excluded.created_at, state=excluded.state,
                          execution_mode=excluded.execution_mode, record_json=excluded.record_json""",
                    (task["task_id"], task["created_at"], task["state"], task["execution_mode"], payload),
                )
                connection.execute(
                    f"""DELETE FROM pick_place_tasks WHERE task_id NOT IN (
                          SELECT task_id FROM pick_place_tasks
                          ORDER BY created_at DESC, task_id DESC LIMIT {placeholder}
                        )""",
                    (self.max_records,),
                )
        except (KeyError, TypeError, ValueError) as exc:
            raise TaskStoreError(f"Failed to persist pick-and-place task: {exc}") from exc
        except (OSError, sqlite3.Error, psycopg.Error) as exc:
            self._raise_database_error("write", exc)

    def list_recent(self, limit: int) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        try:
            with self._lock, self._transaction() as connection:
                rows = connection.execute(
                    f"SELECT record_json FROM pick_place_tasks "
                    f"ORDER BY created_at DESC, task_id DESC LIMIT {self._placeholder}",
                    (min(limit, self.max_records),),
                ).fetchall()
            return [self._decode(row[0]) for row in rows]
        except (OSError, sqlite3.Error, psycopg.Error) as exc:
            self._raise_database_error("read", exc)

    def get(self, task_id: str) -> dict[str, Any] | None:
        try:
            with self._lock, self._transaction() as connection:
                row = connection.execute(
                    f"SELECT record_json FROM pick_place_tasks WHERE task_id = {self._placeholder}",
                    (task_id,),
                ).fetchone()
            return self._decode(row[0]) if row else None
        except (OSError, sqlite3.Error, psycopg.Error) as exc:
            self._raise_database_error("read", exc)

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
            return {"status": "ok", "engine": self._engine}
        except (OSError, sqlite3.Error, psycopg.Error) as exc:
            if self._expose_database_errors:
                return {"status": "error", "engine": self._engine, "error": str(exc)}
            return {"status": "error", "engine": self._engine, "error": "Database unavailable."}


class SQLiteTaskStore(_JsonTaskStore):
    """Local-development and test task repository backed by SQLite."""

    _engine = "sqlite"

    def __init__(self, database_path: Path | str, *, max_records: int = 500) -> None:
        self.database_path = Path(database_path).expanduser().resolve()
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise TaskStoreError(f"Cannot initialize task database '{self.database_path}': {exc}") from exc
        super().__init__(max_records=max_records)

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA busy_timeout=5000")
            with connection:
                yield connection
        finally:
            connection.close()


class PostgreSQLTaskStore(_JsonTaskStore):
    """PostgreSQL task repository selected explicitly through DATABASE_URL."""

    _placeholder = "%s"
    _engine = "postgresql"
    _expose_database_errors = False

    def __init__(self, database_url: str, *, max_records: int = 500) -> None:
        parsed = urlsplit(database_url)
        if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
            raise ValueError("DATABASE_URL must be a PostgreSQL URL with a host.")
        self._database_url = database_url
        super().__init__(max_records=max_records)

    @contextmanager
    def _transaction(self) -> Iterator[psycopg.Connection[Any]]:
        connection = psycopg.connect(self._database_url, connect_timeout=5)
        try:
            with connection:
                yield connection
        finally:
            connection.close()


def create_task_store(
    database_path: Path | str,
    *,
    max_records: int = 500,
    database_url: str | None = None,
) -> TaskStore:
    """Select PostgreSQL when configured; otherwise keep SQLite for local use."""
    configured_url = database_url if database_url is not None else os.getenv("DATABASE_URL")
    if configured_url is not None and configured_url.strip():
        return PostgreSQLTaskStore(configured_url.strip(), max_records=max_records)
    return SQLiteTaskStore(database_path, max_records=max_records)
