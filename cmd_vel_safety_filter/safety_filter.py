# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String

from cmd_vel_safety_filter.filter_core import VelocitySafetyCore


class SafetyFilterNode(Node):
    """ROS 2 node that limits velocity, smooths acceleration, and handles safety stops."""

    def __init__(self):
        super().__init__('safety_filter')

        self.declare_parameter('max_linear_vel', 0.5)
        self.declare_parameter('max_angular_vel', 1.0)
        self.declare_parameter('max_linear_accel', 0.5)
        self.declare_parameter('max_angular_accel', 1.5)
        self.declare_parameter('cmd_timeout', 0.5)
        self.declare_parameter('publish_rate', 20.0)

        max_linear_vel = float(self.get_parameter('max_linear_vel').value)
        max_angular_vel = float(self.get_parameter('max_angular_vel').value)
        max_linear_accel = float(self.get_parameter('max_linear_accel').value)
        max_angular_accel = float(self.get_parameter('max_angular_accel').value)
        self.cmd_timeout = max(0.05, float(self.get_parameter('cmd_timeout').value))
        publish_rate = max(1.0, float(self.get_parameter('publish_rate').value))

        self.core = VelocitySafetyCore(
            max_linear_vel=max_linear_vel,
            max_angular_vel=max_angular_vel,
            max_linear_accel=max_linear_accel,
            max_angular_accel=max_angular_accel,
        )

        self.target_linear = 0.0
        self.target_angular = 0.0
        self.has_received_cmd = False
        self.last_cmd_time = None
        self.estop = False
        self.last_step_time = self.get_clock().now()

        self.sub_cmd = self.create_subscription(
            Twist, 'cmd_vel_raw', self.cmd_callback, 10
        )
        self.sub_estop = self.create_subscription(
            Bool, 'emergency_stop', self.estop_callback, 10
        )
        self.pub_cmd = self.create_publisher(Twist, 'cmd_vel', 10)
        self.pub_status = self.create_publisher(String, 'safety_status', 10)

        self.timer = self.create_timer(1.0 / publish_rate, self.timer_callback)

    def cmd_callback(self, msg: Twist):
        self.target_linear = msg.linear.x
        self.target_angular = msg.angular.z
        self.has_received_cmd = True
        self.last_cmd_time = self.get_clock().now()

    def estop_callback(self, msg: Bool):
        self.estop = bool(msg.data)

    def timer_callback(self):
        now = self.get_clock().now()
        dt = (now - self.last_step_time).nanoseconds / 1e9
        self.last_step_time = now

        timed_out = False
        if self.last_cmd_time is not None:
            elapsed = (now - self.last_cmd_time).nanoseconds / 1e9
            timed_out = elapsed > self.cmd_timeout

        out_linear, out_angular, status = self.core.step(
            target_linear=self.target_linear,
            target_angular=self.target_angular,
            dt=dt,
            has_received_cmd=self.has_received_cmd,
            timed_out=timed_out,
            estop=self.estop,
        )

        twist_msg = Twist()
        twist_msg.linear.x = out_linear
        twist_msg.angular.z = out_angular
        self.pub_cmd.publish(twist_msg)

        status_msg = String()
        status_msg.data = status
        self.pub_status.publish(status_msg)


def main(args=None):
    rclpy.init(args=args)
    node = SafetyFilterNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
