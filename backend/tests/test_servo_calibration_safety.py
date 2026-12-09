"""Comprehensive hardware-independent & C++ parity tests for Part 12."""

import math
import subprocess
from pathlib import Path

import pytest

from app.actuators import ActuatorConfigError, ActuatorLimitError, ActuatorSafetyState
from app.actuators.calibration import (
    CalibrationStatus,
    ServoCalibrationBundle,
    ServoProfile,
    angle_to_pulse_us,
    load_servo_calibration,
    pulse_us_to_angle,
    restore_servo_calibration_backup,
    save_servo_calibration,
    validate_calibration_bundle,
)
from tests.cpp_tools import cpp_compiler
from app.actuators.safety import validate_movement_request, validate_trajectory_against_limits
from app.motion import TrajectoryPlanner
from app.robot import RobotConfig, load_urdf


def _make_test_calibrated_bundle() -> ServoCalibrationBundle:
    """Explicitly labelled test-only simulated calibration fixture."""
    return ServoCalibrationBundle(
        profiles=(
            ServoProfile("M1", "base_joint", "sim-fixture", -1.5708, 1.5708, 0.0, 1, 1000, 2000, 1500, 1.0, 2.0, CalibrationStatus.CALIBRATED),
            ServoProfile("M2", "shoulder_joint", "sim-fixture", -1.5708, 1.5708, 0.0, -1, 1000, 2000, 1500, 1.0, 2.0, CalibrationStatus.CALIBRATED),
            ServoProfile("M3", "elbow_joint", "sim-fixture", -1.5708, 1.5708, 0.0, 1, 1000, 2000, 1500, 1.0, 2.0, CalibrationStatus.CALIBRATED),
            ServoProfile("M4", "gripper_joint", "sim-fixture", 0.0, 0.8, 0.4, 1, 1100, 1900, 1500, 1.5, 3.0, CalibrationStatus.CALIBRATED),
        ),
        verification_notes="TEST-ONLY simulated fixture; not physical hardware calibration.",
    )


def test_pulse_mapping_direction_and_validation() -> None:
    bundle = _make_test_calibrated_bundle()
    assert validate_calibration_bundle(bundle)["valid"] is True

    m1 = bundle.profiles[0]  # direction = +1
    m2 = bundle.profiles[1]  # direction = -1 (inverted)
    assert angle_to_pulse_us(0.0, m1) == 1500
    assert angle_to_pulse_us(1.5708, m1) == 2000
    assert angle_to_pulse_us(-1.5708, m1) == 1000
    assert math.isclose(pulse_us_to_angle(1500, m1), 0.0, abs_tol=1e-4)

    # Inverted direction flips min/max pulse
    assert angle_to_pulse_us(1.5708, m2) == 1000
    assert angle_to_pulse_us(-1.5708, m2) == 2000
    assert math.isclose(pulse_us_to_angle(1000, m2), 1.5708, abs_tol=1e-4)

    with pytest.raises(ActuatorLimitError):
        angle_to_pulse_us(2.5, m1)


def test_calibration_storage_backup_restore_and_corruption(tmp_path: Path) -> None:
    bundle = _make_test_calibrated_bundle()
    cal_file = tmp_path / "servo_cal.json"
    save_servo_calibration(bundle, cal_file)
    reloaded = load_servo_calibration(cal_file)
    assert reloaded.all_calibrated is True

    # Save a second time to create .bak and verify restore
    save_servo_calibration(bundle, cal_file)
    restored = restore_servo_calibration_backup(cal_file)
    assert restored.all_calibrated is True

    # Corrupted JSON rejected
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ActuatorConfigError):
        load_servo_calibration(bad_file)


def test_movement_and_part5_trajectory_validation() -> None:
    bundle = _make_test_calibrated_bundle()

    # Valid movement
    ok = validate_movement_request(
        {"base_joint": 0.0},
        {"base_joint": 0.5},
        duration_s=1.0,
        bundle=bundle,
        safety_state=ActuatorSafetyState.ENABLED,
    )
    assert ok["approved"] is True
    assert "base_joint" in ok["computed_pulses_us"]

    # Exceeds velocity limit (0.5 rad in 0.1 s = 5.0 rad/s > 1.0 rad/s)
    too_fast = validate_movement_request(
        {"base_joint": 0.0},
        {"base_joint": 0.5},
        duration_s=0.1,
        bundle=bundle,
        safety_state=ActuatorSafetyState.ENABLED,
    )
    assert too_fast["approved"] is False

    # Blocked during E-stop
    stopped = validate_movement_request(
        {"base_joint": 0.0},
        {"base_joint": 0.1},
        duration_s=1.0,
        bundle=bundle,
        safety_state=ActuatorSafetyState.ESTOPPED,
    )
    assert stopped["approved"] is False

    # Part 5 trajectory point-by-point validation
    model = load_urdf(RobotConfig.from_env().urdf_path)
    planner = TrajectoryPlanner(model)
    traj = planner.plan(
        {"base_joint": 0.0, "shoulder_joint": 0.0, "elbow_joint": 0.0, "gripper_joint": 0.0},
        {"base_joint": 0.4, "shoulder_joint": -0.3, "elbow_joint": 0.2, "gripper_joint": 0.3},
        speed_scale=0.5,
    )
    res = validate_trajectory_against_limits(traj, bundle, ActuatorSafetyState.ENABLED)
    assert res["approved"] is True
    assert res["checked_points"] > 2


def test_python_cpp_calibration_pulse_parity(tmp_path: Path) -> None:
    """Verify firmware/esp32/include/vision_x_calibration.h matches Python pulse_mapper.py."""
    inc_dir = Path(__file__).resolve().parents[2] / "firmware" / "esp32" / "include"
    cpp_src = tmp_path / "cal_parity.cpp"
    cpp_bin = tmp_path / "cal_parity"

    cpp_src.write_text(
        """
#include <cassert>
#include "vision_x_calibration.h"

int main() {
  // Normal direction (+1): +45 deg in [-90, +90] -> 1750 us
  assert(vision_x::map_mdeg_to_pulse_with_direction(45000, -90000, 90000, 1000, 2000, 1) == 1750);
  // Inverted direction (-1): +45 deg in [-90, +90] -> 1250 us
  assert(vision_x::map_mdeg_to_pulse_with_direction(45000, -90000, 90000, 1000, 2000, -1) == 1250);
  // Out-of-range rejected (returns 0)
  assert(vision_x::map_mdeg_to_pulse_with_direction(95000, -90000, 90000, 1000, 2000, 1) == 0);
  return 0;
}
""",
        encoding="utf-8",
    )
    subprocess.run(
        [cpp_compiler(), "-std=c++17", "-Wall", "-Wextra", f"-I{inc_dir}", str(cpp_src), "-o", str(cpp_bin)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run([str(cpp_bin)], check=True, capture_output=True, text=True)
