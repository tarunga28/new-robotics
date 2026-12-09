"""Comprehensive hardware-independent and native C++ tests for Part 11 actuators."""

import subprocess
from pathlib import Path

import pytest

from app.actuators import (
    ActuatorConfigError,
    ActuatorLimitError,
    ActuatorManager,
    ActuatorSafetyError,
    ActuatorSafetyState,
    ActuatorSystemConfig,
    execute_trajectory_over_protocol,
    validate_joint_targets,
)
from app.communication import CommandDeliveryState, ConnectionManager, SimulatorTransport
from tests.cpp_tools import cpp_compiler
from app.kinematics import ForwardKinematicsEngine, InverseKinematicsSolver
from app.motion import TrajectoryPlanner
from app.robot import RobotConfig, load_urdf


def test_actuator_validation_and_uncalibrated_default() -> None:
    cfg_uncal = ActuatorSystemConfig.default_from_urdf(calibrated=False)
    assert cfg_uncal.is_calibrated is False
    with pytest.raises(ActuatorConfigError):
        validate_joint_targets([0.0, 0.0, 0.0, 0.1], cfg_uncal, require_calibrated=True)

    cfg_cal = ActuatorSystemConfig.default_from_urdf(calibrated=True)
    assert validate_joint_targets([0.0, 0.2, -0.2, 0.3], cfg_cal) == (0.0, 0.2, -0.2, 0.3)

    with pytest.raises(ActuatorLimitError):
        validate_joint_targets([0.0, 0.0, 0.0], cfg_cal)  # wrong count
    with pytest.raises(ActuatorLimitError):
        validate_joint_targets([5.0, 0.0, 0.0, 0.1], cfg_cal)  # out of range
    with pytest.raises(ActuatorLimitError):
        validate_joint_targets([float("nan"), 0.0, 0.0, 0.1], cfg_cal)


def test_actuator_manager_safety_and_part4_part5_trajectory_integration() -> None:
    conn = ConnectionManager()
    cfg = ActuatorSystemConfig.default_from_urdf(calibrated=True)
    mgr = ActuatorManager(config=cfg, connection_manager=conn)

    # Boot starts disabled; commands rejected before enable
    assert mgr.safety_state == ActuatorSafetyState.DISABLED
    with pytest.raises(ActuatorSafetyError):
        mgr.send_command([0.0, 0.0, 0.0, 0.1])

    conn.connect(transport=SimulatorTransport())
    mgr.enable()
    assert mgr.safety_state == ActuatorSafetyState.ENABLED

    # Part 4 IK -> Part 5 Trajectory -> Part 11 Scheduler -> Part 10 SimulatorTransport
    model = load_urdf(RobotConfig.from_env().urdf_path)
    fk = ForwardKinematicsEngine(model)
    ik = InverseKinematicsSolver(fk)
    ik_res = ik.solve_position([0.18, 0.0, 0.22])
    assert ik_res.converged is True

    planner = TrajectoryPlanner(model)
    start_joints = {j.name: 0.0 for j in model.actuated_joints}
    traj = planner.plan(start_joints, ik_res.joint_positions)
    summary = execute_trajectory_over_protocol(traj, mgr, dt_s=0.2)
    assert summary.aborted is False
    assert summary.accepted_waypoints == summary.total_waypoints
    assert summary.accepted_waypoints >= 4

    # Emergency stop latches and blocks commands until explicit reset
    mgr.stop()
    assert mgr.safety_state == ActuatorSafetyState.ESTOPPED
    with pytest.raises(ActuatorSafetyError):
        mgr.send_command([0.0, 0.0, 0.0, 0.1])
    with pytest.raises(ActuatorSafetyError):
        mgr.reset_fault(estop_released=False)

    mgr.reset_fault(estop_released=True)
    assert mgr.safety_state == ActuatorSafetyState.DISABLED
    conn.disconnect()


def test_esp32_firmware_native_cpp_servo_and_safety(tmp_path: Path) -> None:
    """Compile and execute ESP32 C++ actuator, safety, and servo controller modules with g++."""
    fw_dir = Path(__file__).resolve().parents[2] / "firmware" / "esp32"
    inc_dir = fw_dir / "include"
    src_act = fw_dir / "src" / "vision_x_actuators.cpp"
    src_ctrl = fw_dir / "src" / "vision_x_servo_controller.cpp"
    cpp_test = tmp_path / "fw_test.cpp"
    cpp_bin = tmp_path / "fw_test"

    cpp_test.write_text(
        """
#include <cassert>
#include <cmath>
#include "vision_x_config.h"
#include "vision_x_servo_controller.h"

static uint16_t captured_pulses[4] = {0, 0, 0, 0};
static void mock_pwm(int idx, uint16_t pulse_us) { captured_pulses[idx] = pulse_us; }

int main() {
  // 1. GPIO validation: flash pin 6, input-only pin 34, duplicate pin rejected
  assert(!vision_x::is_valid_esp32_servo_output_pin(6));
  assert(!vision_x::is_valid_esp32_servo_output_pin(34));
  assert(vision_x::is_valid_esp32_servo_output_pin(18));

  vision_x::FirmwareConfig bad_cfg;
  bad_cfg.actuators[1].gpio_pin = bad_cfg.actuators[0].gpio_pin;
  assert(!bad_cfg.has_unique_valid_pins());

  // 2. Default config is uncalibrated and cannot enable
  vision_x::FirmwareConfig uncal_cfg;
  assert(!uncal_cfg.is_fully_calibrated_and_valid());
  vision_x::ServoController uncal_ctrl(uncal_cfg, mock_pwm);
  uncal_ctrl.init();
  assert(!uncal_ctrl.enable(100));

  // 3. Test-only calibrated fixture
  vision_x::FirmwareConfig cfg;
  for (int i = 0; i < 4; ++i) {
    cfg.actuators[i].calibrated = true;
    cfg.actuators[i].min_mdeg = -90000;
    cfg.actuators[i].max_mdeg = 90000;
    cfg.actuators[i].min_pulse_us = 1000;
    cfg.actuators[i].max_pulse_us = 2000;
    cfg.actuators[i].max_vel_mdeg_per_s = 60000;
    cfg.actuators[i].max_accel_mdeg_per_s2 = 200000;
  }
  assert(cfg.is_fully_calibrated_and_valid());

  vision_x::ServoController ctrl(cfg, mock_pwm);
  ctrl.init();
  assert(ctrl.safety().state() == vision_x::SafetyState::DISABLED);

  // Handshake via Part 10 HELLO
  vision_x::Packet hello{}, resp{};
  hello.msg_type = static_cast<uint8_t>(vision_x::MessageType::HELLO);
  hello.seq_id = 1;
  assert(ctrl.handle_protocol_packet(hello, resp, 100));
  assert(resp.msg_type == static_cast<uint8_t>(vision_x::MessageType::HELLO_ACK));

  // Explicit enable succeeds after handshake + valid calibration
  assert(ctrl.enable(100));
  assert(ctrl.safety().is_enabled());

  // Send SET_JOINT_TARGET (+45 deg on M1, 0 on others)
  vision_x::Packet cmd{};
  cmd.msg_type = static_cast<uint8_t>(vision_x::MessageType::SET_JOINT_TARGET);
  cmd.seq_id = 2;
  cmd.payload_len = 16;
  int32_t targets[4] = {45000, 0, 0, 0};
  for (int i = 0; i < 4; ++i) {
    uint32_t u = static_cast<uint32_t>(targets[i]);
    cmd.payload[i * 4 + 0] = u & 0xFF;
    cmd.payload[i * 4 + 1] = (u >> 8) & 0xFF;
    cmd.payload[i * 4 + 2] = (u >> 16) & 0xFF;
    cmd.payload[i * 4 + 3] = (u >> 24) & 0xFF;
  }
  assert(ctrl.handle_protocol_packet(cmd, resp, 120));
  assert(resp.msg_type == static_cast<uint8_t>(vision_x::MessageType::COMMAND_ACK));
  assert(resp.payload[3] == 2);  // APPLIED_TO_PWM

  // Rate-limited smooth updates over 1 second (50 ticks of 20ms)
  for (uint32_t t = 140; t <= 1140; t += 20) {
    // Feed watchdog every 200ms
    if (t % 200 == 0) {
      vision_x::Packet ping{};
      ping.msg_type = static_cast<uint8_t>(vision_x::MessageType::PING);
      ping.seq_id = static_cast<uint16_t>(t);
      ping.payload_len = 4;
      ctrl.handle_protocol_packet(ping, resp, t);
    }
    ctrl.tick(t);
  }
  assert(ctrl.actuators().commanded_mdeg(0) == 45000);
  assert(captured_pulses[0] == 1750);  // +45 deg in [-90, +90] -> 1750 us

  // Communication watchdog triggers after timeout (>1000ms)
  ctrl.tick(3000);
  assert(ctrl.safety().state() == vision_x::SafetyState::FAULTED);
  assert(ctrl.safety().last_fault() == vision_x::SafetyFault::COMM_WATCHDOG_TIMEOUT);

  // Reset fault and verify E-stop latch
  assert(ctrl.reset_fault());
  ctrl.trigger_estop();
  assert(ctrl.safety().is_estopped());
  assert(!ctrl.enable(3100));
  return 0;
}
""",
        encoding="utf-8",
    )

    subprocess.run(
        [
            cpp_compiler(),
            "-std=c++17",
            "-Wall",
            "-Wextra",
            f"-I{inc_dir}",
            str(cpp_test),
            str(src_act),
            str(src_ctrl),
            "-o",
            str(cpp_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run([str(cpp_bin)], check=True, capture_output=True, text=True)
