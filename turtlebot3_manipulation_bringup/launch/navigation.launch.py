from pathlib import Path
from ament_index_python.packages import get_package_share_directory as share
from nav2_common.launch import ReplaceString, RewrittenYaml
from launch.conditions import IfCondition
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction,
                            SetLaunchConfiguration)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from waffle_identity import configure_robot, robot_argument


# 일반 Nav2 실행용입니다. 경기장 실물용 설정은 lessons/20-task-allocation/real_nav2.bash에서 따로 조립합니다.
def configure_navigation(context, params):
    actions = []
    if not IfCondition(LaunchConfiguration('use_sim_time')).evaluate(context):
        name, actions = configure_robot(context)
        # 이름이 지정된 실기체라면 도메인뿐 아니라 AMCL 위치 파일도 기체마다 분리합니다.
        if name:
            # ROS domains isolate topics, but AMCL otherwise shares one pose file.
            ros_home = Path(context.environment.get('ROS_HOME') or Path.home() / '.ros').expanduser()
            ros_home.mkdir(parents=True, exist_ok=True)
            # RewrittenYaml은 필요한 키를 바꾼 설정을 만듭니다. 원본 config/nav2.yaml은 유지합니다.
            params = RewrittenYaml(source_file=params, param_rewrites={
                'amcl.ros__parameters.saved_pose_filepath': str(ros_home / f'{name}_amcl_pose.yaml'),
                'amcl.ros__parameters.initialize_at_saved_pose': 'false',
            }, convert_types=True)
    return [*actions, SetLaunchConfiguration('waffle_nav2_params', params)]


def generate_launch_description():
    params = ReplaceString(
        source_file=str(Path(share('turtlebot3_manipulation_bringup'))/'config/nav2.yaml'),
        replacements={'["voxel_layer", "inflation_layer"]': '["voxel_layer", "nvblox_layer", "inflation_layer"]'},
        condition=IfCondition(LaunchConfiguration('nvblox')))
    return LaunchDescription([
        DeclareLaunchArgument('nvblox', default_value='false'),
        DeclareLaunchArgument('map', description='Absolute path to the saved map YAML'),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        # Pi에서 개별 노드로 실행해 구성 요소 컨테이너의 종료 지연을 피합니다.
        DeclareLaunchArgument('use_composition', default_value='False', choices=['True', 'False', 'true', 'false']),
        DeclareLaunchArgument('autostart', default_value='True'),
        robot_argument(),
        # OpaqueFunction은 실행 시점의 인자와 환경을 읽고 여기서 만든 설정을 아래 bringup에 전달합니다.
        OpaqueFunction(function=configure_navigation, args=[params]),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(
            str(Path(share('nav2_bringup')) / 'launch/bringup_launch.py')), launch_arguments={
                'map': LaunchConfiguration('map'), 'use_sim_time': LaunchConfiguration('use_sim_time'),
                'use_composition': LaunchConfiguration('use_composition'),
                'autostart': LaunchConfiguration('autostart'),
                'params_file': LaunchConfiguration('waffle_nav2_params'),
                'use_keepout_zones': 'false', 'use_speed_zones': 'false',
            }.items()),
    ])
