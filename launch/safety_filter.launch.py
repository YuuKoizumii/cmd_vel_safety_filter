# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='cmd_vel_safety_filter',
            executable='safety_filter',
            name='safety_filter',
            output='screen',
            parameters=[{
                'max_linear_vel': 0.5,
                'max_angular_vel': 1.0,
                'max_linear_accel': 0.5,
                'max_angular_accel': 1.5,
                'cmd_timeout': 0.5,
                'publish_rate': 20.0,
            }],
        ),
    ])
