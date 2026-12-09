from pathlib import Path

import yaml

import pytest

from app.robot.hardware_interfaces import HardwareConfigurationError, load_hardware_interfaces
from app.main import app
from fastapi.testclient import TestClient


def test_hardware_interface_api_separates_templates_from_measurement_status() -> None:
    response = TestClient(app).get("/api/v1/robot/hardware-interfaces")
    assert response.status_code == 200
    payload = response.json()
    assert payload["physical_measurements_confirmed"] is False
    for key in ("servo_standard", "servo_gripper", "bearing_main", "shaft_main", "camera_module", "camera_support"):
        assert payload[key]["physical_measurement_status"] == "UNKNOWN"
    assert payload["servo_standard"]["body_length"] == 40.5


def test_hardware_config_fails_closed_for_missing_groups(tmp_path: Path) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(yaml.safe_dump({"hardware_interfaces_mm": {}}), encoding="utf-8")
    with pytest.raises(HardwareConfigurationError, match="Missing hardware interface groups"):
        load_hardware_interfaces(path)
