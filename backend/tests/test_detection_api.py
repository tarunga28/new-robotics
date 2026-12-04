"""FastAPI integration tests for Part 8 OpenCV object detection endpoints."""

import base64

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.vision import encode_image

client = TestClient(app)


def test_detection_api_full_workflow() -> None:
    # 1. Info & status
    info = client.get("/api/v1/vision/detection/info")
    assert info.status_code == 200
    assert "colour" in info.json()["supported_methods"]

    status = client.get("/api/v1/vision/detection/status")
    assert status.status_code == 200

    # 2. Configure valid & invalid
    cfg_ok = client.post(
        "/api/v1/vision/detection/configure",
        json={"method": "colour", "enabled_colours": ["red", "green", "blue"], "min_area_pixels": 150.0},
    )
    assert cfg_ok.status_code == 200

    cfg_bad = client.post(
        "/api/v1/vision/detection/configure",
        json={"method": "colour", "blur_kernel": 4},  # even kernel invalid
    )
    assert cfg_bad.status_code == 422

    # 3. Run detection on a synthetic image with red square + blue circle
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(img, (30, 30), (90, 90), (0, 0, 230), -1)
    cv2.circle(img, (220, 140), 30, (230, 0, 0), -1)
    b64 = base64.b64encode(encode_image(img, "png")).decode("ascii")

    run_resp = client.post("/api/v1/vision/detection/run", json={"image_base64": b64})
    assert run_resp.status_code == 200
    data = run_resp.json()
    assert data["object_count"] == 2
    assert data["coordinate_convention"] == "top_left_pixel_xy"

    # 4. Latest & annotated endpoints
    latest = client.get("/api/v1/vision/detection/latest")
    assert latest.status_code == 200
    assert latest.json()["object_count"] == 2

    annotated = client.get("/api/v1/vision/detection/annotated")
    assert annotated.status_code == 200
    assert annotated.json()["image_base64"]

    # 5. Camera-to-detector pipeline integration
    client.post("/api/v1/vision/camera/initialize", json={"source_type": "test", "width": 160, "height": 120})
    cam_run = client.post("/api/v1/vision/detection/run", json={"use_camera": True})
    assert cam_run.status_code == 200
    assert cam_run.json()["source_is_simulated"] is True
    client.post("/api/v1/vision/camera/stop")
