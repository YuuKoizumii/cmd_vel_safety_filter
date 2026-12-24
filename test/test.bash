#!/bin/bash
# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause
set -eo pipefail

export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST

NODE_PID=""
PUB_PID=""

cleanup() {
  if [ -n "$PUB_PID" ]; then
    kill "$PUB_PID" 2>/dev/null || true
    wait "$PUB_PID" 2>/dev/null || true
  fi
  if [ -n "$NODE_PID" ]; then
    kill "$NODE_PID" 2>/dev/null || true
    wait "$NODE_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "[1/3] Starting safety_filter node..."
ros2 run cmd_vel_safety_filter safety_filter \
  --ros-args -p max_linear_vel:=0.5 -p max_linear_accel:=5.0 -p cmd_timeout:=0.5 &
NODE_PID=$!
sleep 3

echo "[2/3] Testing velocity clamping..."
ros2 topic pub -r 10 /cmd_vel_raw geometry_msgs/msg/Twist "{linear: {x: 2.0}, angular: {z: 0.0}}" >/dev/null 2>&1 &
PUB_PID=$!
sleep 3

STATUS=$(timeout 10 ros2 topic echo /safety_status std_msgs/msg/String --field data --once)
LIN_X=$(timeout 10 ros2 topic echo /cmd_vel geometry_msgs/msg/Twist --field linear.x --once)
echo "Clamp check -> status: $STATUS | linear.x: $LIN_X"
echo "$STATUS" | grep -q "CLAMPED"
echo "$LIN_X" | grep -qE "^0\.5[[:space:]]*$"

kill "$PUB_PID" 2>/dev/null || true
wait "$PUB_PID" 2>/dev/null || true
PUB_PID=""

echo "[3/3] Testing deadman timeout and emergency stop..."
sleep 1.5
STATUS_TO=$(timeout 10 ros2 topic echo /safety_status std_msgs/msg/String --field data --once)
LIN_X_TO=$(timeout 10 ros2 topic echo /cmd_vel geometry_msgs/msg/Twist --field linear.x --once)
echo "Timeout check -> status: $STATUS_TO | linear.x: $LIN_X_TO"
echo "$STATUS_TO" | grep -q "TIMEOUT"
echo "$LIN_X_TO" | grep -qE "^0\.0[[:space:]]*$"

ros2 topic pub -r 10 /cmd_vel_raw geometry_msgs/msg/Twist "{linear: {x: 0.4}, angular: {z: 0.0}}" >/dev/null 2>&1 &
PUB_PID=$!
sleep 2
timeout 10 ros2 topic pub --once /emergency_stop std_msgs/msg/Bool "{data: true}" >/dev/null 2>&1
sleep 1

STATUS_ESTOP=$(timeout 10 ros2 topic echo /safety_status std_msgs/msg/String --field data --once)
LIN_X_ESTOP=$(timeout 10 ros2 topic echo /cmd_vel geometry_msgs/msg/Twist --field linear.x --once)
echo "E-Stop check -> status: $STATUS_ESTOP | linear.x: $LIN_X_ESTOP"
echo "$STATUS_ESTOP" | grep -q "ESTOP"
echo "$LIN_X_ESTOP" | grep -qE "^0\.0[[:space:]]*$"

echo "All ROS 2 integration tests passed!"
