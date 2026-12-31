"""Launch a PC-only lesson. Never creates a Nav2 client or assigns tasks."""

# 터미널 A에서 실행합니다. 19강은 이 폴더의 bash gazebo.bash 4, 20강은 ../20-task-allocation의 bash gazebo.bash입니다.
# 종료할 때 이 터미널에서 Ctrl+C를 누르면 여기서 시작한 구성 요소를 함께 정리합니다.

import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parent
COMPOSE = ['docker', 'compose', '-f', str(ROOT / 'web/compose.yaml')]


# 자식 프로세스 그룹 단위로 종료 신호를 보내고 정리될 때까지 기다립니다.
def shutdown(process):
    # start_new_session isolates each launcher and its children. Gazebo's GUI
    # also needs the interrupt, otherwise it can survive the server and launcher.
    if process.poll() is not None:
        return
    for sig, timeout in ((signal.SIGINT, 12), (signal.SIGTERM, 5)):
        try:
            os.killpg(process.pid, sig)
            process.wait(timeout=timeout)
            return
        except ProcessLookupError:
            process.wait()
            return
        except subprocess.TimeoutExpired:
            continue
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--robots', type=int, choices=range(1, 5), default=2)
    # action='store_true'는 옵션 이름을 적으면 참, 생략하면 거짓입니다.
    parser.add_argument('--web', action='store_true')
    parser.add_argument('--gazebo', action='store_true', help='use Gazebo Jetty physics and GUI')
    parser.add_argument('--domain', type=int, default=19)
    parser.add_argument('--arena', action='store_true', help='lesson 20, arena_1216_final')
    parser.add_argument('--drop-once', metavar='ROBOT')
    args = parser.parse_args()
    # 20강은 4대 고정입니다. --domain은 관제용이므로 로봇별 Nav2가 쓰는 81~84를 피합니다.
    if args.arena and (args.robots != 4 or args.domain in range(81, 85)):
        parser.error('Arena needs four robots and an RMF domain outside 81–84')
    if args.arena and not args.gazebo:
        parser.error('--arena requires --gazebo')
    if args.gazebo and args.drop_once:
        parser.error('--drop-once requires the kinematic mock')
    if args.drop_once and args.drop_once not in [f'waffle{i+1}' for i in range(args.robots)]:
        parser.error('Choose an active robot for --drop-once')
    os.chdir(ROOT)
    # 이 프로세스와 자식들의 ROS 탐색 범위를 로컬 PC로 한정합니다. 다른 터미널에는 자동으로 전파되지 않습니다.
    os.environ.pop('ROS_LOCALHOST_ONLY', None)
    os.environ.update(ROS_DOMAIN_ID=str(args.domain), ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST')
    os.environ.setdefault('RMW_IMPLEMENTATION', 'rmw_fastrtps_cpp')
    signal.signal(signal.SIGTERM, signal.default_int_handler)

    # ExitStack에 등록한 정리 함수는 블록을 나갈 때 등록 역순으로 실행됩니다.
    with ExitStack() as cleanup:
        def start(cmd):
            process = subprocess.Popen(cmd, start_new_session=True)
            cleanup.callback(shutdown, process)
            return process

        # 종료된 컨테이너는 up에서 재사용합니다. 실행 중인 웹만 중복 기동을 막습니다. 기존 A의 상태와 http://localhost:3019/ 를 확인하세요.
        if args.web:
            if subprocess.check_output(COMPOSE + ['ps', '--quiet']).strip():
                parser.error('실습 웹이 이미 실행 중입니다. 기존 화면을 이용하거나 먼저 종료하세요.')
            # 다른 앱이 같은 포트를 사용하는 경우 기존 프로세스는 건드리지 않습니다.
            import socket
            for port in (3019, 3000, 8000):
                with socket.socket() as probe:
                    if probe.connect_ex(('127.0.0.1', port)) == 0:
                        parser.error(f'localhost:{port} 사용 중. 기존 프로그램을 확인하세요.')
            cleanup.callback(subprocess.run, COMPOSE + ['down'])
            subprocess.run(COMPOSE + ['up', '-d', '--wait'], check=True)
            print('Open-RMF Web   http://localhost:3000/robots', flush=True)

        gazebo = None
        if args.gazebo:
            from gazebo_world import build_world
            # Gazebo 통신도 실행별로 분리합니다. GZ_PARTITION은 ROS_DOMAIN_ID와 다른 설정입니다.
            os.environ.update(GZ_PARTITION=f'waffle19_{os.getuid()}_{os.getpid()}',
                              GZ_IP='127.0.0.1')
            folder = Path(cleanup.enter_context(TemporaryDirectory(prefix='waffle19-')))
            from arena_map import ARENA
            # gui는 화면 시점, scene은 물리 월드입니다. 경기장을 선택하면 둘 다 20강용으로 바뀝니다.
            gui = ARENA / 'arena.gui' if args.arena else ROOT / 'config/lesson19.gui'
            scene = build_world(folder, args.robots, args.arena)
            gazebo = start(['gz', 'sim', '-r', '--gui-config', str(gui),
                            str(scene)])

        nav = None
        # 20강에서만 로봇별 Nav2 네 세트를 자동 실행합니다. 따로 Nav2를 또 실행하지 마세요.
        if args.arena:
            nav = start(['ros2', 'launch', str(ARENA / 'navigation.launch.py')])
        # 관제 도메인에서 스케줄·공용 구간·디스패처 노드를 시작합니다.
        core = start(['ros2', 'launch', str(ROOT / 'core.launch.py'),
                      'web:=' + str(args.web).lower()])
        time.sleep(2)
        # 명령을 단어별 리스트로 만듭니다. extend는 여러 항목, append는 한 항목을 추가합니다.
        cmd = [sys.executable, '-u', 'fleet.py', '--robots', str(args.robots)]
        if gazebo:
            cmd.extend(['--mode', 'gazebo'])
        # 경기장 그래프를 전달하면 fleet.py도 그에 맞는 fleet.yaml을 선택합니다.
        if args.arena:
            cmd.extend(['--graph', str(ARENA / 'graph.yaml')])
        if args.drop_once:
            cmd.extend(['--drop-once', args.drop_once])
        if args.web:
            cmd.append('--web')
        print(f'관제 도메인 {args.domain}에서 준비 중입니다. READY 표시를 기다리세요.', flush=True)
        fleet = start(cmd)
        # poll()이 None이면 프로세스가 실행 중입니다. 필수 프로세스가 끝나면 정리 단계로 넘어갑니다.
        while core.poll() is None and fleet.poll() is None:
            if nav and nav.poll() is not None:
                raise SystemExit('Nav2 launch exited')
            if gazebo and gazebo.poll() is not None:
                print('Gazebo exited. Stopping the lesson.')
                return
            time.sleep(0.25)
        raise SystemExit(f'Lesson ended (core={core.poll()}, fleet={fleet.poll()})')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('모의 실습을 종료했습니다.')
