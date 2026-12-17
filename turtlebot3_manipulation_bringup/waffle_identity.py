"""Shared identity rules for the four physical Waffles in lesson 19."""

# 실물용 이름표입니다. 딕셔너리 컴프리헨션으로 waffle1~4를 51~54에 연결합니다.
# 같은 네트워크에서 이 번호를 쓰는 실물 세트가 중복되지 않는지 확인하세요. 경기장 시뮬레이션은 81~84를 씁니다.
DOMAINS = {f'waffle{i}': 50 + i for i in range(1, 5)}
# 실물 관제 노드는 한 곳에 모입니다. 로봇마다 이 값으로 바꾸면 개별 기체를 구분할 수 없습니다.
RMF_DOMAIN = 29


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
