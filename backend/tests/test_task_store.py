from pathlib import Path

import pytest

from app.pick_place.task_store import SQLiteTaskStore, TaskStoreError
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
