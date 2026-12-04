"""FastAPI integration tests for Part 7 camera and image endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_vision_camera_api_full_workflow() -> None:
    # 1. Info & status
    info = client.get("/api/v1/vision/camera/info")
    assert info.status_code == 200
    assert "supported_formats" in info.json()

    # 2. Initialize deterministic test source with continuous capture
    init = client.post(
        "/api/v1/vision/camera/initialize",
        json={
            "source_type": "test",
            "width": 160,
            "height": 120,
            "fps": 30.0,
            "image_format": "png",
            "start_continuous": True,
        },
    )
    assert init.status_code == 200
    assert init.json()["initialized"] is True
    assert init.json()["is_simulated"] is True

    status = client.get("/api/v1/vision/camera/status")
    assert status.status_code == 200
    assert status.json()["running"] is True

    # 3. Single capture with base64 + storage
    cap = client.post(
        "/api/v1/vision/camera/capture",
        json={"save": True, "include_base64": True},
    )
    assert cap.status_code == 200
    cap_data = cap.json()
    assert cap_data["metadata"]["width"] == 160
    assert cap_data["saved_filename"] is not None
    assert cap_data["image_base64"]

    # 4. Latest buffered frame
    frame = client.get("/api/v1/vision/camera/frame")
    assert frame.status_code == 200
    assert frame.json()["metadata"]["color_space"] == "BGR"

    # 5. Validate image via base64 and via permitted stored filename
    val_b64 = client.post(
        "/api/v1/vision/image/validate",
        json={"image_base64": cap_data["image_base64"]},
    )
    assert val_b64.status_code == 200
    assert val_b64.json()["valid"] is True

    val_file = client.post(
        "/api/v1/vision/image/validate",
        json={"stored_filename": cap_data["saved_filename"]},
    )
    assert val_file.status_code == 200
    assert val_file.json()["valid"] is True

    # 6. Path traversal rejected
    bad_val = client.post(
        "/api/v1/vision/image/validate",
        json={"stored_filename": "../README.md"},
    )
    assert bad_val.status_code == 400

    # 7. Stop camera
    stop = client.post("/api/v1/vision/camera/stop")
    assert stop.status_code == 200
    assert stop.json()["running"] is False

    # 8. Invalid source rejected
    bad_init = client.post(
        "/api/v1/vision/camera/initialize",
        json={"source_type": "unknown_cam"},
    )
    assert bad_init.status_code == 422
