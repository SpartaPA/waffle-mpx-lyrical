"""Open-RMF services for one classroom group. Use wall time in both modes."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import IfElseSubstitution, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    uri = IfElseSubstitution(LaunchConfiguration('web'), 'ws://127.0.0.1:8000/_internal')
    return LaunchDescription([
        DeclareLaunchArgument('web', default_value='false'),
        DeclareLaunchArgument('trajectories', default_value='false'),
        Node(package='rmf_traffic_ros2', executable='rmf_traffic_schedule',
             name='rmf_traffic_schedule_primary', output='screen'),
        Node(package='rmf_traffic_ros2', executable='rmf_traffic_blockade',
             output='screen'),
        Node(package='rmf_fleet_adapter', executable='mutex_group_supervisor',
             output='screen'),
        Node(package='rmf_task_ros2', executable='rmf_task_dispatcher',
             parameters=[{'bidding_time_window': 2.0,
                          'server_uri': ParameterValue(uri, value_type=str),
                          'use_unique_hex_string_with_task_id': True}],
             output='screen'),
        Node(package='rmf_visualization_schedule', executable='schedule_visualizer_node',
             condition=IfCondition(LaunchConfiguration('trajectories')),
             parameters=[{'initial_map_name': 'L1', 'port': 8006}], output='screen'),
    ])
