# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause

import math
import pytest

from cmd_vel_safety_filter.filter_core import VelocitySafetyCore


def test_idle_before_first_command():
    core = VelocitySafetyCore()
    lin, ang, status = core.step(1.0, 1.0, dt=0.1, has_received_cmd=False, timed_out=False, estop=False)
    assert lin == 0.0
    assert ang == 0.0
    assert status == 'IDLE'


def test_velocity_clamping():
    core = VelocitySafetyCore(max_linear_vel=0.5, max_angular_vel=1.0, max_linear_accel=10.0, max_angular_accel=10.0)
    lin, ang, status = core.step(2.0, -3.0, dt=1.0, has_received_cmd=True, timed_out=False, estop=False)
    assert lin == pytest.approx(0.5)
    assert ang == pytest.approx(-1.0)
    assert status == 'CLAMPED'


def test_acceleration_smoothing():
    core = VelocitySafetyCore(max_linear_vel=1.0, max_linear_accel=0.5)
    lin1, _, status1 = core.step(0.5, 0.0, dt=0.2, has_received_cmd=True, timed_out=False, estop=False)
    assert lin1 == pytest.approx(0.1)
    assert status1 == 'SMOOTHING'

    lin2, _, status2 = core.step(0.5, 0.0, dt=1.0, has_received_cmd=True, timed_out=False, estop=False)
    assert lin2 == pytest.approx(0.5)
    assert status2 == 'OK'


def test_timeout_smooth_deceleration():
    core = VelocitySafetyCore(max_linear_vel=1.0, max_linear_accel=1.0)
    core.step(0.5, 0.0, dt=1.0, has_received_cmd=True, timed_out=False, estop=False)

    lin1, _, status1 = core.step(0.5, 0.0, dt=0.2, has_received_cmd=True, timed_out=True, estop=False)
    assert lin1 == pytest.approx(0.3)
    assert status1 == 'TIMEOUT'

    lin2, _, status2 = core.step(0.5, 0.0, dt=0.5, has_received_cmd=True, timed_out=True, estop=False)
    assert lin2 == pytest.approx(0.0)
    assert status2 == 'TIMEOUT'


def test_emergency_stop_immediate():
    core = VelocitySafetyCore(max_linear_vel=1.0, max_linear_accel=0.5)
    core.step(0.5, 0.5, dt=2.0, has_received_cmd=True, timed_out=False, estop=False)

    lin, ang, status = core.step(0.5, 0.5, dt=0.05, has_received_cmd=True, timed_out=False, estop=True)
    assert lin == 0.0
    assert ang == 0.0
    assert status == 'ESTOP'


def test_invalid_nan_and_inf_input():
    core = VelocitySafetyCore()
    lin, ang, status = core.step(math.nan, 0.0, dt=0.1, has_received_cmd=True, timed_out=False, estop=False)
    assert lin == 0.0
    assert ang == 0.0
    assert status == 'INVALID_INPUT'

    lin2, ang2, status2 = core.step(0.2, math.inf, dt=0.1, has_received_cmd=True, timed_out=False, estop=False)
    assert lin2 == 0.0
    assert ang2 == 0.0
    assert status2 == 'INVALID_INPUT'
