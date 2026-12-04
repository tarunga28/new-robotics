"""Central safety coordinator wrapping Part 11 ActuatorManager & fault history (Part 12)."""

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
import threading
from typing import Any

from app.actuators.actuator_manager import ActuatorManager, shared_actuator_manager


@dataclass(frozen=True)
class SafetyEvent:
    timestamp: str
    event_type: str
    detail: str

    def to_dict(self) -> dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "detail": self.detail,
        }


class SafetyCoordinator:
    """Coordinates latched E-stop, fault log, and watchdog diagnostics."""

    def __init__(self, actuator_manager: ActuatorManager | None = None) -> None:
        self._mgr = actuator_manager or shared_actuator_manager
        self._events: deque[SafetyEvent] = deque(maxlen=100)
        self._lock = threading.RLock()

    def _record(self, event_type: str, detail: str) -> None:
        self._events.append(
            SafetyEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                event_type=event_type,
                detail=detail,
            )
        )

    def trigger_emergency_stop(self, reason: str = "API emergency-stop requested") -> dict[str, Any]:
        with self._lock:
            status = self._mgr.stop(reason_code=1)
            self._record("EMERGENCY_STOP", reason)
            return status

    def reset_fault(self, *, estop_released: bool = True) -> dict[str, Any]:
        with self._lock:
            status = self._mgr.reset_fault(estop_released=estop_released)
            self._record("FAULT_RESET", "Fault cleared; actuators remain DISABLED.")
            return status

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            st = self._mgr.get_status_dict()
            return {
                "safety_state": st["safety_state"],
                "estop_latched": st["safety_state"] == "estopped",
                "watchdog_fault": st["safety_state"] == "faulted",
                "hardware_connected": st["hardware_connected"],
                "physical_estop_verified": False,
            }

    def get_diagnostics(self) -> dict[str, Any]:
        with self._lock:
            return {
                "status": self.get_status(),
                "actuator_diagnostics": self._mgr.diagnostics.to_dict(),
                "recent_events": [e.to_dict() for e in self._events],
            }


shared_safety_coordinator = SafetyCoordinator()
