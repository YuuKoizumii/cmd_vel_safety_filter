# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause

import math


class VelocitySafetyCore:
    """Velocity clamping, acceleration smoothing, and safety state machine."""

    def __init__(
        self,
        max_linear_vel: float = 0.5,
        max_angular_vel: float = 1.0,
        max_linear_accel: float = 0.5,
        max_angular_accel: float = 1.5,
    ):
        self.max_linear_vel = abs(float(max_linear_vel))
        self.max_angular_vel = abs(float(max_angular_vel))
        self.max_linear_accel = abs(float(max_linear_accel))
        self.max_angular_accel = abs(float(max_angular_accel))
        self.current_linear = 0.0
        self.current_angular = 0.0

    @staticmethod
    def _ramp(current: float, target: float, max_delta: float) -> float:
        diff = target - current
        if abs(diff) <= max_delta:
            return target
        return current + math.copysign(max_delta, diff)

    def step(
        self,
        target_linear: float,
        target_angular: float,
        dt: float,
        has_received_cmd: bool,
        timed_out: bool,
        estop: bool,
    ) -> tuple[float, float, str]:
        """Compute safe output velocities and status string for one cycle."""
        safe_dt = max(0.0, float(dt))

        if estop:
            self.current_linear = 0.0
            self.current_angular = 0.0
            return 0.0, 0.0, 'ESTOP'

        if not has_received_cmd:
            self.current_linear = 0.0
            self.current_angular = 0.0
            return 0.0, 0.0, 'IDLE'

        if timed_out:
            self.current_linear = self._ramp(
                self.current_linear, 0.0, self.max_linear_accel * safe_dt
            )
            self.current_angular = self._ramp(
                self.current_angular, 0.0, self.max_angular_accel * safe_dt
            )
            return self.current_linear, self.current_angular, 'TIMEOUT'

        if not (math.isfinite(target_linear) and math.isfinite(target_angular)):
            self.current_linear = 0.0
            self.current_angular = 0.0
            return 0.0, 0.0, 'INVALID_INPUT'

        clamped_linear = max(
            -self.max_linear_vel, min(self.max_linear_vel, float(target_linear))
        )
        clamped_angular = max(
            -self.max_angular_vel, min(self.max_angular_vel, float(target_angular))
        )
        was_clamped = (
            clamped_linear != target_linear or clamped_angular != target_angular
        )

        new_linear = self._ramp(
            self.current_linear, clamped_linear, self.max_linear_accel * safe_dt
        )
        new_angular = self._ramp(
            self.current_angular, clamped_angular, self.max_angular_accel * safe_dt
        )
        is_smoothing = (
            abs(new_linear - clamped_linear) > 1e-6
            or abs(new_angular - clamped_angular) > 1e-6
        )

        self.current_linear = new_linear
        self.current_angular = new_angular

        if was_clamped:
            status = 'CLAMPED'
        elif is_smoothing:
            status = 'SMOOTHING'
        else:
            status = 'OK'

        return self.current_linear, self.current_angular, status
