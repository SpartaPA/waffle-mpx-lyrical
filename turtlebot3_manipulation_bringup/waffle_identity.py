"""Shared identity rules for the four physical Waffles in lesson 19."""

import os


def team_domains(team):
    # 실물 6팀에 관제 1개와 로봇 4개씩 할당. 기존 1팀 번호와 가상 실습 61~66, 81~84는 유지.
    starts = {'1': 51, '2': 35, '3': 39, '4': 43, '5': 47, '6': 55}
    if team not in starts:
        raise ValueError('WAFFLE_TEAM must be 1..6')
    first = starts[team]
    return 28 + int(team), {f'waffle{i+1}': first + i for i in range(4)}


RMF_DOMAIN, DOMAINS = team_domains(os.environ.get('WAFFLE_TEAM', '1'))


# 예를 들어 waffle2가 보낼 /robot_description의 노드 이름은 waffle2_state_publisher입니다.
def publisher_name(name):
    return f'{name}_state_publisher'


def check_publisher(name, publishers):
    # Inspect the real /robot_description writers, not a second marker node.
    # 발행자가 정확히 한 개이며 이름이 맞아야 통과합니다. 두 개면 같은 도메인의 중복 브링업을 확인하세요.
    found = [p.node_name for p in publishers]
    if found != [publisher_name(name)]:
        raise RuntimeError(
            f'expected one /robot_description from {publisher_name(name)}, got {found}. '
            'Check Pi identity, domain and duplicate bringups.')


def robot_argument():
    from launch.actions import DeclareLaunchArgument
    return DeclareLaunchArgument(
        # *DOMAINS는 딕셔너리의 키를 하나씩 펼칩니다. 빈 문자열은 이름을 따로 지정하지 않은 경우입니다.
        'robot_name', default_value='', choices=['', *DOMAINS],
        description='Physical Waffle name (defaults to WAFFLE_NAME). Leave both unset for standalone use.')


def configure_robot(context):
    """Apply before launching any ROS processes. Leave unnamed setups alone."""
    from launch.actions import LogInfo, SetEnvironmentVariable
    from launch.substitutions import LaunchConfiguration

    # 예를 들어 robot_name:=waffle3과 환경 변수 WAFFLE_NAME을 함께 지정하려면 값이 일치해야 합니다.
    env_name = context.environment.get('WAFFLE_NAME', '')
    argument = LaunchConfiguration('robot_name').perform(context)
    if argument and env_name and argument != env_name:
        raise ValueError(f'robot_name={argument} conflicts with WAFFLE_NAME={env_name}')
    name = argument or env_name
    if not name:
        return '', []
    if name not in DOMAINS:
        raise ValueError('WAFFLE_NAME must be waffle1, waffle2, waffle3 or waffle4')
    # 환경 변수는 문자열이므로 도메인 숫자도 str로 변환해 비교합니다.
    domain = str(DOMAINS[name])
    current = context.environment.get('ROS_DOMAIN_ID')
    if current and current != domain:
        raise ValueError(f'{name} needs domain {domain}, got {current}. '
                         f'Run source ~/waffle_mpx/src/tools/waffle_env.bash {name}')
    # 이름과 함께 launch에서 실행할 환경 설정 목록을 돌려줍니다. 각 노드를 띄우기 전에 적용합니다.
    return name, [
        SetEnvironmentVariable('WAFFLE_NAME', name),
        SetEnvironmentVariable('ROS_DOMAIN_ID', domain),
        LogInfo(msg=f'[Waffle] {name}  ROS_DOMAIN_ID={domain}'),
    ]


def check_ports(opencr, lidar):
    """실기체에서만 사용. 포트를 열기 전에 경로, 접근 권한, 별칭 중복을 확인합니다."""
    from pathlib import Path

    for device, path in (('OpenCR', opencr), ('LDS-03', lidar)):
        if not Path(path).is_char_device() or not os.access(path, os.R_OK | os.W_OK):
            raise ValueError(f'{device} 포트 {path} 확인 필요. /dev/serial/by-id와 dialout 권한을 확인하세요.')
    if os.path.samefile(opencr, lidar):
        raise ValueError('OpenCR과 LDS-03 포트는 서로 달라야 합니다.')
