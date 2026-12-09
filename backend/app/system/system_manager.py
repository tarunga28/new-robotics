"""Unified VISION-X system lifecycle, readiness, and shutdown manager (Part 15)."""

from datetime import datetime, timezone
import threading
from typing import Any

from app.actuators import shared_actuator_manager
from app.actuators.calibration import shared_servo_calibration_manager
from app.actuators.safety import shared_safety_coordinator
from app.communication import shared_connection_manager
from app.pick_place import shared_pick_place_manager
from app.robot import RobotConfig, load_urdf
from app.simulation import shared_simulation_engine
from app.vision.calibration import shared_calibration_manager
from app.vision.camera import shared_camera_manager

VISION_X_VERSION = "1.0.0-software"


class SystemManager:
    """Coordinates startup validation, subsystem status, and graceful shutdown."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._started_at: str | None = None
        self._urdf_valid: bool = False
        self._urdf_error: str | None = None

    def startup(self) -> dict[str, Any]:
        """Validate core software subsystems at boot without enabling physical actuators."""
        with self._lock:
            self._started_at = datetime.now(timezone.utc).isoformat()
            try:
                model = load_urdf(RobotConfig.from_env().urdf_path)
                self._urdf_valid = len(model.actuated_joints) == 4
                self._urdf_error = None
            except Exception as exc:  # noqa: BLE001
                self._urdf_valid = False
                self._urdf_error = str(exc)
            # Ensure actuators remain DISABLED at startup
            shared_actuator_manager.disable()
            return self.get_readiness()

    def shutdown(self) -> None:
        """Controlled shutdown: cancel tasks, disable actuators, close transport & camera."""
        with self._lock:
            shared_pick_place_manager.cancel_active()
            shared_actuator_manager.disable()
            shared_connection_manager.disconnect()
            try:
                shared_camera_manager.stop()
            except Exception:  # noqa: BLE001
                pass

    def get_info(self) -> dict[str, Any]:
        return {
            "project": "VISION-X",
            "version": VISION_X_VERSION,
            "execution_mode": "SIMULATION_ONLY",
            "actuator_count": 4,
            "actuators": ["M1:Base", "M2:Shoulder", "M3:Elbow", "M4:Gripper"],
            "controller": "Raspberry Pi 5 (4GB) + ESP32 DevKit (USB Serial)",
            "started_at": self._started_at,
        }

    def get_components(self) -> dict[str, Any]:
        comm = shared_connection_manager.get_status_dict()
        act = shared_actuator_manager.get_status_dict()
        safety = shared_safety_coordinator.get_status()
        cal = shared_calibration_manager.bundle.to_dict()
        servo_cal = shared_servo_calibration_manager.bundle
        pp = shared_pick_place_manager.get_status()
        database = shared_pick_place_manager.database_health()
        return {
            "robot_model": {"valid": self._urdf_valid, "error": self._urdf_error},
            "simulation": {"available": True, "engine": "MuJoCo"},
            "camera": {"status": shared_camera_manager.get_status()},
            "camera_calibration": {"is_calibrated": cal["is_calibrated"]},
            "communication": comm,
            "actuators": act,
            "servo_calibration": {"all_calibrated": servo_cal.all_calibrated},
            "safety": safety,
            "pick_place": pp,
            "database": database,
        }

    def get_readiness(self) -> dict[str, Any]:
        comm = shared_connection_manager.get_status_dict()
        act = shared_actuator_manager.get_status_dict()
        return {
            "application_running": True,
            "backend_ready": self._urdf_valid,
            "simulation_available": True,
            "camera_available": bool(shared_camera_manager.get_status().get("connected", False)),
            "esp32_connected": bool(comm["hardware_connected"]),
            "actuators_enabled": act["safety_state"] == "enabled",
            "physical_hardware_verified": False,
            "task_history_database": shared_pick_place_manager.database_health()["status"],
        }

    def get_status(self) -> dict[str, Any]:
        return {
            "info": self.get_info(),
            "readiness": self.get_readiness(),
        }

    def get_diagnostics(self) -> dict[str, Any]:
        return {
            "readiness": self.get_readiness(),
            "components": self.get_components(),
            "communication_diagnostics": shared_connection_manager.diagnostics.to_dict(),
            "safety_diagnostics": shared_safety_coordinator.get_diagnostics(),
        }


shared_system_manager = SystemManager()
