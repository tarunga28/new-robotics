"""Load configurable nominal hardware envelopes without assuming physical measurements."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from app.robot.robot_config import _default_repo_root


class HardwareConfigurationError(ValueError):
    """Raised when the hardware configuration is absent or malformed."""


def hardware_configuration_path() -> Path:
    raw = os.getenv("ROBOT_PRINT_CONFIG_PATH")
    path = Path(raw).expanduser() if raw else _default_repo_root() / "robot" / "config" / "3d_printing.yaml"
    if not path.is_absolute():
        path = _default_repo_root() / path
    return path.resolve()


def load_hardware_interfaces(path: Path | str | None = None) -> dict[str, Any]:
    """Read selected CAD parameter groups, marking physical dimensions UNKNOWN by default."""
    source = Path(path).expanduser().resolve() if path is not None else hardware_configuration_path()
    try:
        raw = yaml.safe_load(source.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise HardwareConfigurationError(f"Unable to load hardware config '{source}': {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("hardware_interfaces_mm"), dict):
        raise HardwareConfigurationError("hardware_interfaces_mm must be a mapping")

    interfaces = raw["hardware_interfaces_mm"]
    required = ("servo_standard", "servo_gripper", "bearing_main", "shaft_main", "camera_support")
    missing = [name for name in required if not isinstance(interfaces.get(name), dict)]
    if missing:
        raise HardwareConfigurationError(f"Missing hardware interface groups: {', '.join(missing)}")

    result: dict[str, Any] = {}
    for name in required:
        entry = dict(interfaces[name])
        # Explicit status wins; older configs without it remain honestly unknown.
        entry.setdefault("physical_measurement_status", "UNKNOWN")
        if entry["physical_measurement_status"] not in {"UNKNOWN", "MEASURED", "DATASHEET_VERIFIED"}:
            raise HardwareConfigurationError(
                f"Invalid physical_measurement_status for {name}: {entry['physical_measurement_status']}"
            )
        result[name] = entry

    camera_module = interfaces.get("electronics_enclosures", {}).get("camera_module")
    if not isinstance(camera_module, dict):
        raise HardwareConfigurationError("Missing camera module interface configuration")
    result["camera_module"] = dict(camera_module)
    result["source"] = str(source)
    result["physical_measurements_confirmed"] = all(
        entry.get("physical_measurement_status") in {"MEASURED", "DATASHEET_VERIFIED"}
        for entry in result.values()
        if isinstance(entry, dict)
    )
    return result
