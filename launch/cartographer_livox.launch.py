from launch import LaunchDescription
from launch_ros.actions import Node
from launch.substitutions import ThisLaunchFileDir
import os


def generate_launch_description():
    config_dir = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'config'
    )

    return LaunchDescription([
        Node(
            package='cartographer_ros',
            executable='cartographer_node',
            name='cartographer_node',
            output='screen',
            parameters=[{
                'use_sim_time': True
            }],
            arguments=[
                '-configuration_directory', config_dir,
                '-configuration_basename', 'livox_2d.lua'
            ],
            remappings=[
                ('scan', '/scan'),
                ('odom', '/odom'),
                ('imu', '/imu/data'),
            ]
        ),

        Node(
            package='cartographer_ros',
            executable='cartographer_occupancy_grid_node',
            name='cartographer_occupancy_grid_node',
            output='screen',
            parameters=[{
                'use_sim_time': True
            }],
            arguments=[
                '-resolution', '0.05',
                '-publish_period_sec', '1.0'
            ]
        )
    ])
