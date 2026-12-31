#!/usr/bin/python3
"""한 Pi에서 Nav2 한 세트 실행. Ctrl+C 시 관리 노드를 먼저 내린 후 이 세션만 종료."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

MANAGER = '/lifecycle_manager_nav2'
PACKAGE = 'turtlebot3_manipulation_bringup'


def command(argv):
    if len(argv) == 2 and argv[0] == '--arena-params':
        # 20강에서 생성한 임시 파라미터에도 동일한 종료 절차를 적용합니다.
        folder = Path(__file__).resolve().parents[1] / 'lessons/20-task-allocation/arena'
        return ['ros2', 'launch', '--noninteractive', 'nav2_bringup', 'bringup_launch.py',
                'map:=' + str(folder / 'arena_1216_final.yaml'),
                'params_file:=' + str(Path(argv[1]).resolve()), 'use_composition:=False', 'autostart:=False',
                'use_keepout_zones:=False', 'use_speed_zones:=False', 'use_sim_time:=False']
    if len(argv) != 1 or not Path(argv[0]).is_file():
        raise SystemExit('사용법  python3 tools/nav2_session.py /절대경로/파일.yaml')
    return ['ros2', 'launch', '--noninteractive', PACKAGE, 'navigation.launch.py',
            'use_composition:=False', 'autostart:=False',
            'map:=' + str(Path(argv[0]).resolve())]


def managers():
    result = subprocess.run(['ros2', 'node', 'list', '--no-daemon', '--spin-time', '2'],
                            check=True, text=True, stdout=subprocess.PIPE, timeout=10)
    return result.stdout.splitlines().count(MANAGER)


def activate(child):
    # 기동 직후 DDS 서비스 검색이 끝나기 전에 map_server 상태 변경을 요청하면
    # 응답을 잃을 수 있습니다. 관리 노드가 보일 때까지 기다린 뒤 한 번만 시작합니다.
    for _ in range(12):
        if child.poll() is not None:
            return False
        count = managers()
        if count > 1:
            return False
        if count == 1:
            break
    else:
        return False
    print('Nav2 활성화 중 · RViz에서 초기 위치를 지정하세요.', flush=True)
    startup = subprocess.Popen(['ros2', 'service', 'call', MANAGER + '/manage_nodes',
                                'nav2_msgs/srv/ManageLifecycleNodes', '{command: 0}'],
                               stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        end = time.monotonic() + 120
        while time.monotonic() < end and child.poll() is None:
            try:
                output, _ = startup.communicate(timeout=1)
                return startup.returncode == 0 and 'success=True' in output
            except subprocess.TimeoutExpired:
                continue
        return False
    finally:
        if startup.poll() is None:
            startup.kill()
            startup.wait()


def finish(child):
    # 다른 도메인이나 이전 실행의 프로세스를 이름으로 일괄 종료하지 않습니다.
    if child.poll() is not None:
        return
    try:
        if managers() == 1 and child.poll() is None:
            reply = subprocess.run(['ros2', 'service', 'call', MANAGER + '/manage_nodes',
                                    'nav2_msgs/srv/ManageLifecycleNodes', '{command: 4}'],
                                   timeout=14, capture_output=True, text=True)
            if reply.returncode or 'success=True' not in reply.stdout:
                print('Nav2 종료 응답을 확인하지 못했습니다. 종료 뒤 노드 목록을 확인하세요.', file=sys.stderr)
    except subprocess.SubprocessError as exc:
        print(f'Nav2 종료 확인 실패  {exc}', file=sys.stderr)
    for sig, seconds in ((signal.SIGINT, 20), (signal.SIGTERM, 6), (signal.SIGKILL, 3)):
        try:
            if sig == signal.SIGINT:
                # --noninteractive 모드에서는 launch가 자식에게 신호를 전달합니다.
                child.send_signal(sig)
            else:
                os.killpg(child.pid, sig)
        except ProcessLookupError:
            break
        try:
            child.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            continue
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            break
    child.wait(timeout=3)


def main(argv):
    from waffle_identity import DOMAINS
    cmd = command(argv)
    name = os.environ.get('WAFFLE_NAME')
    if name not in DOMAINS or os.environ.get('ROS_DOMAIN_ID') != str(DOMAINS[name]):
        raise SystemExit('해당 Pi에서 먼저 source src/tools/waffle_env.bash waffle1 등으로 호기를 지정하세요.')
    if managers():
        raise SystemExit('같은 도메인에 Nav2가 이미 있습니다. 호기와 실행 중인 터미널을 확인하세요.')
    print(f'{name} · domain {DOMAINS[name]} · 주행 정지 후 이 터미널에서 Ctrl+C', flush=True)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    child = subprocess.Popen(cmd, start_new_session=True)
    try:
        if not activate(child):
            print('활성화 실패. 센서, 초기 위치, 중복 노드와 위 오류를 확인하세요.', file=sys.stderr)
            return 1
        print('Nav2 활성화 완료', flush=True)
        return child.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        finish(child)
        print('Nav2 세션 종료')


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
