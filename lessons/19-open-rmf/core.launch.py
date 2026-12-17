"""Open-RMF services for one classroom group. Use wall time in both modes."""

# 19강과 20강에서 공통으로 실행합니다. demo.py를 쓸 때 이 파일을 별도로 또 실행하지 마세요.

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import IfElseSubstitution, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


# ros2 launch가 호출하는 함수입니다. LaunchDescription 안에 실행할 노드와 조건을 나열합니다.
def generate_launch_description():
    # web 인자가 참일 때만 로컬 웹 서버의 주소를 넘깁니다.
    uri = IfElseSubstitution(LaunchConfiguration('web'), 'ws://127.0.0.1:8000/_internal')
    return LaunchDescription([
        DeclareLaunchArgument('web', default_value='false'),
        DeclareLaunchArgument('trajectories', default_value='false'),
        # 교통 스케줄은 각 기체가 언제 어느 경로를 쓸지 공유합니다.
        Node(package='rmf_traffic_ros2', executable='rmf_traffic_schedule',
             name='rmf_traffic_schedule_primary', output='screen'),
        Node(package='rmf_traffic_ros2', executable='rmf_traffic_blockade',
             output='screen'),
        # 같은 mutex 이름을 가진 공용 구간의 사용 권한을 관리합니다.
        Node(package='rmf_fleet_adapter', executable='mutex_group_supervisor',
             output='screen'),
        # 자동 요청의 입찰을 받습니다. 이 실습의 waffle 플릿 안에서 어느 기체가 맡을지는 플릿 어댑터가 계획합니다.
        # 기본 QuickestFinishEvaluator는 플릿별 제안에서 요청 작업의 예상 완료 시각을 비교합니다.
        # 이 구성은 waffle 한 플릿이므로 로봇 네 대가 디스패처에 따로 입찰하지 않습니다.
        Node(package='rmf_task_ros2', executable='rmf_task_dispatcher',
             # parameters는 설정 사전(dict)을 담은 리스트입니다. bidding_time_window의 단위는 초입니다.
             # Gazebo에서만 2.0 → 3.0으로 바꾼 뒤 전체를 재시작하세요. 같은 workload의 응답 시간을 재고 2.0으로 되돌립니다.
             # 입찰을 받는 시간입니다. 로봇별 대기 초, 경로 점유 시간, 비용 가중치와는 별개입니다.
             parameters=[{'bidding_time_window': 2.0,
                          'server_uri': ParameterValue(uri, value_type=str),
                          # 작업 ID에 고유 문자열을 붙입니다. tasks.csv와 states.csv를 연결할 때 전체 ID를 쓰세요.
                          'use_unique_hex_string_with_task_id': True}],
             output='screen'),
        # trajectories가 참일 때만 계획 경로를 시각화하는 노드가 실행됩니다.
        Node(package='rmf_visualization_schedule', executable='schedule_visualizer_node',
             condition=IfCondition(LaunchConfiguration('trajectories')),
             parameters=[{'initial_map_name': 'L1', 'port': 8006}], output='screen'),
    ])
