from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import uuid

import pytest
import psycopg

from app.pick_place.task_store import (
    PostgreSQLTaskStore,
    SQLiteTaskStore,
    TaskStoreError,
    create_task_store,
)
from app.pick_place import task_store as task_store_module
from app.main import app
from app.pick_place import shared_pick_place_manager
from fastapi.testclient import TestClient


def _record(task_id: str, *, state: str = "COMPLETED") -> dict[str, object]:
    return {
        "task_id": task_id,
        "created_at": f"2026-01-01T00:00:0{task_id[-1]}+00:00",
        "state": state,
        "execution_mode": "simulation",
        "transitions": ["INITIALIZING", state],
    }


def test_task_store_survives_reopen_and_returns_newest_first(tmp_path: Path) -> None:
    path = tmp_path / "tasks.sqlite3"
    first = SQLiteTaskStore(path, max_records=3)
    first.save(_record("task-1"))
    first.save(_record("task-2"))

    reopened = SQLiteTaskStore(path, max_records=3)
    reopened.save(_record("task-3"))
    assert [task["task_id"] for task in reopened.list_recent(3)] == ["task-3", "task-2", "task-1"]
    assert reopened.get("task-2")["transitions"] == ["INITIALIZING", "COMPLETED"]
    assert reopened.health()["status"] == "ok"


def test_task_store_retention_and_input_validation(tmp_path: Path) -> None:
    store = SQLiteTaskStore(tmp_path / "tasks.sqlite3", max_records=2)
    for index in range(3):
        store.save(_record(f"task-{index}"))
    assert len(store.list_recent(50)) == 2
    with pytest.raises(ValueError, match="positive integer"):
        store.list_recent(0)
    with pytest.raises(TaskStoreError, match="Failed to persist"):
        store.save({"task_id": "bad", "created_at": "now", "state": "DONE", "execution_mode": "simulation", "value": float("nan")})


def test_task_storage_failure_has_a_structured_503(monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenStore:
        def list_recent(self, limit: int) -> list[dict[str, object]]:
            raise TaskStoreError("database unavailable")

    original = shared_pick_place_manager._task_store
    monkeypatch.setattr(shared_pick_place_manager, "_task_store", BrokenStore())
    try:
        response = TestClient(app).get("/api/v1/pick-place/tasks")
        assert response.status_code == 503
        assert response.json()["detail"] == "Task history storage is unavailable."
    finally:
        monkeypatch.setattr(shared_pick_place_manager, "_task_store", original)


def test_task_store_factory_prefers_database_url_and_defaults_to_sqlite(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert isinstance(create_task_store(tmp_path / "tasks.sqlite3"), SQLiteTaskStore)
    selected = object()
    monkeypatch.setattr(task_store_module, "PostgreSQLTaskStore", lambda *args, **kwargs: selected)
    monkeypatch.setenv("DATABASE_URL", "postgresql://test@localhost/vision_x")
    assert create_task_store(tmp_path / "ignored-by-postgres.sqlite3") is selected
    monkeypatch.delenv("DATABASE_URL")
    assert create_task_store(
        tmp_path / "ignored.sqlite3", database_url="postgresql://test@localhost/vision_x"
    ) is selected


def test_postgres_connection_errors_do_not_expose_database_url_or_driver_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = "postgresql://user@database.internal/vision_x"

    def fail_connect(*args: object, **kwargs: object) -> None:
        raise psycopg.OperationalError("driver-detail-marker")

    monkeypatch.setattr(psycopg, "connect", fail_connect)
    with pytest.raises(TaskStoreError) as error:
        PostgreSQLTaskStore(database_url)
    assert "driver-detail-marker" not in str(error.value)
    assert "database.internal" not in str(error.value)
    assert error.value.__cause__ is None


def test_postgresql_task_store_retains_and_recovers_records() -> None:
    database_url = os.getenv("VISION_X_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set VISION_X_TEST_DATABASE_URL to an isolated PostgreSQL test database.")

    prefix = f"pg-it-{uuid.uuid4().hex}-"
    store = PostgreSQLTaskStore(database_url, max_records=2)
    start = datetime.now(timezone.utc)
    task_ids = [f"{prefix}{index}" for index in range(3)]
    try:
        for index, task_id in enumerate(task_ids):
            task = _record(task_id)
            task["created_at"] = (start + timedelta(seconds=index)).isoformat()
            store.save(task)

        reopened = PostgreSQLTaskStore(database_url, max_records=2)
        recent = reopened.list_recent(10)
        assert [task["task_id"] for task in recent] == list(reversed(task_ids[1:]))
        assert reopened.get(task_ids[2])["transitions"] == ["INITIALIZING", "COMPLETED"]
        assert reopened.get(task_ids[0]) is None
        assert reopened.health() == {"status": "ok", "engine": "postgresql"}
    finally:
        with psycopg.connect(database_url) as connection:
            connection.execute(
                "DELETE FROM pick_place_tasks WHERE task_id LIKE %s",
                (f"{prefix}%",),
            )
