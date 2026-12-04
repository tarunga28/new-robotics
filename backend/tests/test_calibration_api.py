"""FastAPI endpoint tests for Part 9 camera calibration and coordinate conversion."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_calibration_api_lifecycle() -> None:
    # Reset first
    r_reset = client.post("/api/v1/vision/calibration/reset")
    assert r_reset.status_code == 200
    assert r_reset.json()["is_calibrated"] is False

    # Info endpoint
    r_info = client.get("/api/v1/vision/calibration/info")
    assert r_info.status_code == 200
    assert r_info.json()["coordinate_frame"] == "robot_base"

    # Uncalibrated conversion returns 409
    r_uncal = client.post("/api/v1/vision/coordinates/pixel-to-world", json={"u": 200.0, "v": 200.0})
    assert r_uncal.status_code == 409

    # Planar calibration
    r_planar = client.post(
        "/api/v1/vision/calibration/planar",
        json={
            "pixel_points": [[100, 100], [500, 100], [500, 400], [100, 400]],
            "world_points": [[0.05, -0.10], [0.25, -0.10], [0.25, 0.05], [0.05, 0.05]],
            "image_width": 640,
            "image_height": 480,
            "workspace_z_m": 0.0,
        },
    )
    assert r_planar.status_code == 200
    assert r_planar.json()["is_calibrated"] is True

    # Validate
    r_val = client.post("/api/v1/vision/calibration/validate")
    assert r_val.status_code == 200
    assert r_val.json()["valid"] is True

    # Pixel -> World
    r_p2w = client.post("/api/v1/vision/coordinates/pixel-to-world", json={"u": 300.0, "v": 250.0})
    assert r_p2w.status_code == 200
    body = r_p2w.json()
    assert body["coordinate_frame"] == "robot_base"
    assert body["depth_known"] is True

    # World -> Pixel
    r_w2p = client.post(
        "/api/v1/vision/coordinates/world-to-pixel",
        json={
            "x": body["robot_base_position"]["x"],
            "y": body["robot_base_position"]["y"],
        },
    )
    assert r_w2p.status_code == 200
    assert abs(r_w2p.json()["pixel"]["u"] - 300.0) < 0.5
    assert abs(r_w2p.json()["pixel"]["v"] - 250.0) < 0.5

    # Clean up
    client.post("/api/v1/vision/calibration/reset")
