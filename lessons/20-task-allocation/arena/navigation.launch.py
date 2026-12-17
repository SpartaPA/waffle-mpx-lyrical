"""Four isolated Lyrical Nav2 stacks for the Gazebo classroom only."""
# demo.py가 경기장 Gazebo를 시작할 때 한 번 실행합니다. 실물은 real_nav2.bash를 사용합니다.
from pathlib import Path
from launch import LaunchDescription
from launch_ros.actions import Node

ROOT = Path(__file__).resolve().parent


def generate_launch_description():
    actions = []
    # range의 끝값 85는 포함하지 않습니다. 81~84에 각각 독립된 Nav2를 띄웁니다.
    for domain in range(81, 85):
        nodes = []
        # 튜플에서 패키지 이름과 실행 파일 이름을 꺼냅니다. 각 도메인에 아래 다섯 노드가 생깁니다.
        for package, executable in [('nav2_map_server', 'map_server'),
                                    ('nav2_planner', 'planner_server'),
                                    ('nav2_controller', 'controller_server'),
                                    ('nav2_bt_navigator', 'bt_navigator'),
                                    ('nav2_lifecycle_manager', 'lifecycle_manager')]:
            # 기본 설정 파일을 지정하고 필요한 노드는 아래에서 설정을 바꾸거나 추가합니다.
            parameters = [str(ROOT / 'nav2.yaml')]
            # 네 대 모두 같은 지도 파일을 읽지만 각자 자기 도메인의 /map을 발행합니다.
            if executable == 'map_server':
                parameters = [{'yaml_filename': str(ROOT / 'arena_1216_final.yaml')}]
            # append로 구간 주행에 쓸 행동 트리 파일을 더합니다.
            elif executable == 'bt_navigator':
                parameters.append({'default_nav_to_pose_bt_xml': str(ROOT / 'navigate.xml')})
            elif executable == 'lifecycle_manager':
                # 관리자 자신을 추가하기 전의 노드 목록을 복사합니다. autostart로 앞의 네 노드를 활성화합니다.
                parameters = [{'autostart': True, 'node_names': list(nodes), 'bond_timeout': 8.0}]
            nodes.append(executable)
            # additional_env는 이 프로세스에만 적용됩니다. 부모 터미널의 RMF 도메인은 유지됩니다.
            actions.append(Node(package=package, executable=executable, name=executable,
                                additional_env={'ROS_DOMAIN_ID': str(domain),
                                                'ROS_AUTOMATIC_DISCOVERY_RANGE': 'LOCALHOST'},
                                parameters=parameters, output='screen',
                                arguments=['--ros-args', '--log-level', 'warn']))
    return LaunchDescription(actions)
