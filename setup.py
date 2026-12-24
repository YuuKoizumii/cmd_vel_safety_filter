# SPDX-FileCopyrightText: 2026 Yuu Koizumi
# SPDX-License-Identifier: BSD-3-Clause

from glob import glob
import os
from setuptools import find_packages, setup

package_name = 'cmd_vel_safety_filter'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Yuu Koizumi',
    maintainer_email='s25c1042cv@chibatech.ac.jp',
    description='Velocity command safety limiter and acceleration smoother for ROS 2',
    license='BSD-3-Clause',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'safety_filter = cmd_vel_safety_filter.safety_filter:main',
        ],
    },
)
