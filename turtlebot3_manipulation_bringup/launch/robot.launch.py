"""Start the Waffle MPX controllers and the hardware for the selected backend."""
from pathlib import Path

import xacro
from ament_index_python.packages import get_package_share_directory as share
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from waffle_identity import check_ports, configure_robot, publisher_name, robot_argument


def camera_options(config_dir, mode, project3, stereo, wrist_near):
    near = wrist_near == 'true'
    if near and (mode != 'hardware' or project3.lower() != 'true' or stereo.lower() != 'false'):
        raise ValueError('wrist_near requires mode:=hardware project3_cameras:=true stereo:=false')
    options = {
        'camera_namespace': '', 'camera_name': 'camera',
        'align_depth.enable': 'true', 'enable_sync': 'true',
        'config_file': str(config_dir / 'd435_stereo.yaml') if stereo.lower() == 'true' else "''",
        'enable_infra1': stereo, 'enable_infra2': stereo,
        'depth_module.infra_profile': '640,480,30',
        'depth_module.depth_profile': '424,240,30' if near else '640,480,30',
        'rgb_camera.color_profile': '1280,720,30' if near else '640,480,30',
    }
    if near:
        preset = config_dir / 'd435_wrist_near.json'
        if not preset.is_file():
            raise FileNotFoundError(f'{preset} is missing. Rebuild turtlebot3_manipulation_bringup.')
        options['json_file_path'] = str(preset)
    return options


# 실물 브링업은 각 Pi에서 진행합니다. 먼저 해당 기체의 이름으로 tools/waffle_env.bash를 source하세요.
def start(context):
    def arg(name):
        return LaunchConfiguration(name).perform(context)

    mode = arg('mode')
    # hardware 모드일 때만 WAFFLE_NAME과 robot_name을 검사하고 도메인 설정 동작을 준비합니다.
    name, setup = configure_robot(context) if mode == 'hardware' else ('', [])
    if mode == 'hardware':
        check_ports(arg('opencr_port'), arg('lidar_port'))
    config_dir = Path(share('turtlebot3_manipulation_bringup')) / 'config'
    camera = camera_options(config_dir, mode, arg('project3_cameras'), arg('stereo'), arg('wrist_near'))
    if arg('camera') == 'false' and any(arg(k).lower() == 'true' for k in ('stereo', 'project3_cameras', 'wrist_near')):
        raise ValueError('Camera options require camera:=true')
    simulated = mode == 'isaac'
    description = Path(share('turtlebot3_manipulation_description'))
    # xacro 인자로 선택한 하드웨어와 센서 구성을 모델 설명에 반영합니다.
    model = xacro.process_file(str(description / 'urdf/turtlebot3_manipulation.urdf.xacro'), mappings={
        'use_sim': str(simulated).lower(),
        'use_fake_hardware': str(mode == 'mock').lower(),
        'opencr_port': arg('opencr_port'),
        'project3_cameras': arg('project3_cameras'),
        'camera_mount_xyz': arg('camera_mount_xyz'),
        'camera_mount_rpy': arg('camera_mount_rpy'),
    }).toxml()
    clock = {'use_sim_time': simulated}
    config = str(config_dir / 'hardware_controller_manager.yaml')
    controllers = ['joint_state_broadcaster', 'diff_drive_controller', 'arm_controller', 'gripper_controller']
    nodes = [
        # *setup을 펼쳐 ROS 노드보다 먼저 실행합니다. 아래 노드 이름은 RMF가 실물 기체를 대조할 때 사용합니다.
        *setup,
        Node(package='robot_state_publisher', executable='robot_state_publisher',
             name=publisher_name(name) if name else None,
             parameters=[clock, {'robot_description': ParameterValue(model, value_type=str)}]),
        Node(package='controller_manager', executable='ros2_control_node', parameters=[clock, config]),
    ]
    # 실물에서만 센서 드라이버를 추가합니다. 실기체 주행용 Nav2는 같은 Pi의 별도 터미널에서 켭니다.
    if mode == 'hardware':
        controllers.append('imu_broadcaster')
        nodes.extend([
            Node(package='coin_d4_driver', executable='single_coin_d4_node',
                 parameters=[str(Path(share('coin_d4_driver')) / 'params/single_lidar_node.yaml'),
                             {'port': arg('lidar_port'), 'frame_id': 'base_scan'}]),
        ])
        if arg('camera') == 'true':
            nodes.append(IncludeLaunchDescription(PythonLaunchDescriptionSource(
                str(Path(share('realsense2_camera')) / 'launch/rs_launch.py')),
                launch_arguments=camera.items()))
    # 제어기를 시작하고 속도 명령과 오도메트리 토픽을 같은 도메인의 Nav2가 사용하는 이름에 연결합니다.
    nodes.append(Node(package='controller_manager', executable='spawner',
                      arguments=[*controllers, '--param-file', config, '--activate-as-group', '--switch-timeout', '120',
                                 '--controller-ros-args',
                                 '-r /diff_drive_controller/cmd_vel:=/cmd_vel -r /diff_drive_controller/odom:=/odom -r /imu_broadcaster/imu:=/imu']))
    return nodes


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mode', default_value='hardware', choices=['hardware', 'mock', 'isaac']),
        robot_argument(),
        DeclareLaunchArgument('camera', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('stereo', default_value='false'),
        DeclareLaunchArgument('opencr_port', default_value='/dev/ttyACM0'),
        DeclareLaunchArgument('lidar_port', default_value='/dev/ttyUSB0'),
        DeclareLaunchArgument('project3_cameras', default_value='false'),
        DeclareLaunchArgument('wrist_near', default_value='false', choices=['false', 'true'],
                              description='R6 wrist D435 only. Short-range depth for stationary grasping.'),
        DeclareLaunchArgument('camera_mount_xyz', default_value='0.1061547 0 0.065'),
        DeclareLaunchArgument('camera_mount_rpy', default_value='0 0 0'),
        OpaqueFunction(function=start),
    ])
