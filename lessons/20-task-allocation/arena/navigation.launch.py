"""Four isolated Lyrical Nav2 stacks for the Gazebo classroom only."""
from pathlib import Path
from launch import LaunchDescription
from launch_ros.actions import Node

ROOT = Path(__file__).resolve().parent


def generate_launch_description():
    actions = []
    for domain in range(81, 85):
        nodes = []
        for package, executable in [('nav2_map_server', 'map_server'),
                                    ('nav2_planner', 'planner_server'),
                                    ('nav2_controller', 'controller_server'),
                                    ('nav2_bt_navigator', 'bt_navigator'),
                                    ('nav2_lifecycle_manager', 'lifecycle_manager')]:
            parameters = [str(ROOT / 'nav2.yaml')]
            if executable == 'map_server':
                parameters = [{'yaml_filename': str(ROOT / 'arena_1216_final.yaml')}]
            elif executable == 'bt_navigator':
                parameters.append({'default_nav_to_pose_bt_xml': str(ROOT / 'navigate.xml')})
            elif executable == 'lifecycle_manager':
                parameters = [{'autostart': True, 'node_names': list(nodes), 'bond_timeout': 8.0}]
            nodes.append(executable)
            actions.append(Node(package=package, executable=executable, name=executable,
                                additional_env={'ROS_DOMAIN_ID': str(domain),
                                                'ROS_AUTOMATIC_DISCOVERY_RANGE': 'LOCALHOST'},
                                parameters=parameters, output='screen',
                                arguments=['--ros-args', '--log-level', 'warn']))
    return LaunchDescription(actions)
