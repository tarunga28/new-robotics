"""Thread-safe ActuatorManager integrating safety, validation, and Part 10 protocol."""

import threading
from typing import Any

from app.actuators.actuator_config import ActuatorSystemConfig
from app.actuators.actuator_errors import ActuatorConfigError, ActuatorSafetyError
from app.actuators.actuator_types import ActuatorDiagnostics, ActuatorSafetyState
from app.actuators.actuator_validation import validate_joint_targets
from app.communication import (
    CommandDeliveryState,
    CommandResult,
    ConnectionManager,
    ConnectionState,
    NotConnectedError,
    shared_connection_manager,
)


class ActuatorManager:
    """Manages four-servo command safety, enable/disable, E-stop, and Part 10 transport."""

    def __init__(
        self,
        config: ActuatorSystemConfig | None = None,
        connection_manager: ConnectionManager | None = None,
    ) -> None:
        self._config = config or ActuatorSystemConfig.default_from_urdf(calibrated=False)
        self._conn = connection_manager or shared_connection_manager
        self._safety_state = ActuatorSafetyState.DISABLED
        self._diagnostics = ActuatorDiagnostics()
        self._lock = threading.RLock()

    @property
    def config(self) -> ActuatorSystemConfig:
        return self._config

    @property
    def safety_state(self) -> ActuatorSafetyState:
        return self._safety_state

    @property
    def diagnostics(self) -> ActuatorDiagnostics:
        return self._diagnostics

    def connect(self, *, use_simulator: bool = False, device_path: str | None = None) -> dict[str, Any]:
        with self._lock:
            self._conn.connect(use_simulator=use_simulator, device_path=device_path)
            return self.get_status_dict()

    def enable(self, *, allow_uncalibrated_in_sim: bool = False) -> dict[str, Any]:
        with self._lock:
            if self._conn.state != ConnectionState.CONNECTED:
                raise NotConnectedError("Transport must be connected before enabling actuators.")
            if self._safety_state in (ActuatorSafetyState.ESTOPPED, ActuatorSafetyState.FAULTED):
                raise ActuatorSafetyError("Cannot enable while E-stop or fault is latched; reset fault first.")
            if not self._conn.is_simulated and not self._config.allow_live_hardware:
                raise ActuatorSafetyError(
                    "Live hardware control is disabled (set VISION_X_ALLOW_LIVE_HARDWARE=true to permit)."
                )
            if not self._config.is_calibrated and not (self._conn.is_simulated and allow_uncalibrated_in_sim):
                self._diagnostics.safety_faults += 1
                raise ActuatorConfigError(
                    "Actuator profiles are uncalibrated; cannot enable until valid calibration is supplied."
                )
            self._safety_state = ActuatorSafetyState.ENABLED
            return self.get_status_dict()

    def disable(self) -> dict[str, Any]:
        with self._lock:
            if self._safety_state == ActuatorSafetyState.ENABLED:
                self._safety_state = ActuatorSafetyState.DISABLED
            return self.get_status_dict()

    def stop(self, reason_code: int = 1) -> dict[str, Any]:
        with self._lock:
            self._safety_state = ActuatorSafetyState.ESTOPPED
            self._diagnostics.safety_faults += 1
            self._diagnostics.last_error = f"Emergency stop activated (reason={reason_code})."
            if self._conn.state == ConnectionState.CONNECTED:
                self._conn.send_emergency_stop(reason_code=reason_code)
            return self.get_status_dict()

    def reset_fault(self, *, estop_released: bool = True) -> dict[str, Any]:
        with self._lock:
            if not estop_released:
                raise ActuatorSafetyError("Cannot reset fault while emergency-stop condition remains active.")
            self._safety_state = ActuatorSafetyState.DISABLED
            self._diagnostics.last_error = None
            return self.get_status_dict()

    def send_command(self, targets_rad: list[float]) -> CommandResult:
        with self._lock:
            self._diagnostics.command_count += 1
            if self._safety_state != ActuatorSafetyState.ENABLED:
                self._diagnostics.rejected_commands += 1
                raise ActuatorSafetyError(
                    f"Actuators are not enabled (current state: {self._safety_state.value})."
                )
            validated = validate_joint_targets(
                targets_rad,
                self._config,
                require_calibrated=not self._conn.is_simulated,
            )
            res = self._conn.send_joint_targets(list(validated))
            if res.delivery_state in (CommandDeliveryState.ACCEPTED, CommandDeliveryState.EXECUTED):
                self._diagnostics.accepted_commands += 1
                self._diagnostics.last_acknowledged_targets_rad = list(validated)
            elif res.delivery_state == CommandDeliveryState.TIMED_OUT:
                self._diagnostics.communication_timeouts += 1
                self._diagnostics.rejected_commands += 1
                self._safety_state = ActuatorSafetyState.FAULTED
                self._diagnostics.last_error = res.detail
            else:
                self._diagnostics.rejected_commands += 1
                self._diagnostics.last_error = res.detail
            return res

    def get_info_dict(self) -> dict[str, Any]:
        return {
            "actuator_count": len(self._config.actuators),
            "calibrated": self._config.is_calibrated,
            "allow_live_hardware": self._config.allow_live_hardware,
            "command_rate_hz": self._config.command_rate_hz,
            "actuators": [a.to_dict() for a in self._config.actuators],
        }

    def get_status_dict(self) -> dict[str, Any]:
        with self._lock:
            conn_status = self._conn.get_status_dict()
            return {
                "safety_state": self._safety_state.value,
                "calibrated": self._config.is_calibrated,
                "is_simulated": conn_status["is_simulated"],
                "hardware_connected": conn_status["hardware_connected"],
                "connection_state": conn_status["connection_state"],
                "last_acknowledged_targets_rad": self._diagnostics.last_acknowledged_targets_rad,
            }


shared_actuator_manager = ActuatorManager()
