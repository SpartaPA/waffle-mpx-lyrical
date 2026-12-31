"""Waffle Pi 기본 펌웨어 + LDS-03 전용. 팔 장착 기체는 robot.launch.py 사용."""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory as share
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, Shutdown
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue
from waffle_identity import check_ports, configure_robot, publisher_name, robot_argument
import xacro


def start(context):
    name, setup = configure_robot(context)
    if not name:
        raise ValueError('먼저 source src/tools/waffle_env.bash waffle1 등으로 호기를 지정하세요.')
    check_ports(LaunchConfiguration('opencr_port').perform(context),
                LaunchConfiguration('lidar_port').perform(context))
    base = Path(share('turtlebot3_manipulation_description')) / 'urdf/waffle_base.urdf.xacro'
    model = xacro.process_file(str(base)).toxml()
    # ROS 2 Lyrical의 turtlebot3_ros는 바퀴, IMU, odom과 odom TF를 함께 담당합니다.
    # 별도 ros2_control이나 두 번째 /odom 발행자를 띄우지 않습니다.
    return [
        *setup,
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             name=publisher_name(name), parameters=[{'robot_description': ParameterValue(model, value_type=str)}]),
        Node(package='coin_d4_driver', executable='single_coin_d4_node',
             # 관제 PC에서 launch 구성을 검사할 때는 Pi 전용 드라이버의 경로를 찾지 않습니다.
             parameters=[PathJoinSubstitution([FindPackageShare('coin_d4_driver'),
                                               'params', 'single_lidar_node.yaml']),
                         {'port': LaunchConfiguration('lidar_port'), 'frame_id': 'base_scan'}],
             on_exit=Shutdown(reason='LDS-03 stopped')),
        Node(package='turtlebot3_manipulation_bringup', executable='base_cmd_timeout',
             on_exit=Shutdown(reason='Wheel command timeout node stopped')),
        Node(package='turtlebot3_node', executable='turtlebot3_ros', output='screen',
             arguments=['-i', LaunchConfiguration('opencr_port')],
             parameters=[{'namespace': ParameterValue('', value_type=str),
                          'enable_stamped_cmd_vel': True, 'opencr.id': 200,
                          'opencr.baud_rate': 1000000, 'opencr.protocol_version': 2.0,
                          'wheels.separation': 0.287, 'wheels.radius': 0.033,
                          'motors.profile_acceleration_constant': 214.577, 'motors.profile_acceleration': 0.0,
                          'sensors.bumper_1': 0, 'sensors.bumper_2': 0, 'sensors.illumination': 0,
                          'sensors.ir': 0, 'sensors.sonar': 0,
                          'odometry.publish_tf': True, 'odometry.use_imu': True,
                          'odometry.frame_id': 'odom', 'odometry.child_frame_id': 'base_footprint'}],
             remappings=[('cmd_vel', 'base/cmd_vel')], on_exit=Shutdown(reason='OpenCR driver stopped')),
    ]


def generate_launch_description():
    return LaunchDescription([
        robot_argument(),
        DeclareLaunchArgument('opencr_port', default_value='/dev/ttyACM0'),
        DeclareLaunchArgument('lidar_port', default_value='/dev/ttyUSB0'),
        OpaqueFunction(function=start),
    ])
