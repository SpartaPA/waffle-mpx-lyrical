"""Launch a PC-only lesson. Never creates a Nav2 client or assigns tasks."""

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
    parser.add_argument('--web', action='store_true')
    parser.add_argument('--gazebo', action='store_true', help='use Gazebo Jetty physics and GUI')
    parser.add_argument('--domain', type=int, default=19)
    parser.add_argument('--arena', action='store_true', help='lesson 20, arena_1216_final')
    parser.add_argument('--drop-once', metavar='ROBOT')
    args = parser.parse_args()
    if args.arena and (args.robots != 4 or args.domain in range(81, 85)):
        parser.error('Arena needs four robots and an RMF domain outside 81–84')
    if args.arena and not args.gazebo:
        parser.error('--arena requires --gazebo')
    if args.gazebo and args.drop_once:
        parser.error('--drop-once requires the kinematic mock')
    if args.drop_once and args.drop_once not in [f'waffle{i+1}' for i in range(args.robots)]:
        parser.error('Choose an active robot for --drop-once')
    os.chdir(ROOT)
    os.environ.pop('ROS_LOCALHOST_ONLY', None)
    os.environ.update(ROS_DOMAIN_ID=str(args.domain), ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST')
    os.environ.setdefault('RMW_IMPLEMENTATION', 'rmw_fastrtps_cpp')
    signal.signal(signal.SIGTERM, signal.default_int_handler)

    with ExitStack() as cleanup:
        def start(cmd):
            process = subprocess.Popen(cmd, start_new_session=True)
            cleanup.callback(shutdown, process)
            return process

        if args.web:
            if subprocess.check_output(COMPOSE + ['ps', '--all', '--quiet']).strip():
                parser.error('실습 웹이 이미 실행 중입니다. 기존 화면을 이용하거나 먼저 종료하세요.')
            cleanup.callback(subprocess.run, COMPOSE + ['down'])
            subprocess.run(COMPOSE + ['up', '-d', '--wait'], check=True)
            print('Open-RMF Web   http://localhost:3000/robots', flush=True)

        gazebo = None
        if args.gazebo:
            from gazebo_world import build_world
            os.environ.update(GZ_PARTITION=f'waffle19_{os.getuid()}_{os.getpid()}',
                              GZ_IP='127.0.0.1')
            folder = Path(cleanup.enter_context(TemporaryDirectory(prefix='waffle19-')))
            from arena_map import ARENA
            gui = ARENA / 'arena.gui' if args.arena else ROOT / 'config/lesson19.gui'
            scene = build_world(folder, args.robots, args.arena)
            gazebo = start(['gz', 'sim', '-r', '--gui-config', str(gui),
                            str(scene)])

        nav = None
        if args.arena:
            nav = start(['ros2', 'launch', str(ARENA / 'navigation.launch.py')])
        core = start(['ros2', 'launch', str(ROOT / 'core.launch.py'),
                      'web:=' + str(args.web).lower()])
        time.sleep(2)
        cmd = [sys.executable, '-u', 'fleet.py', '--robots', str(args.robots)]
        if gazebo:
            cmd.extend(['--mode', 'gazebo'])
        if args.arena:
            cmd.extend(['--graph', str(ARENA / 'graph.yaml')])
        if args.drop_once:
            cmd.extend(['--drop-once', args.drop_once])
        if args.web:
            cmd.append('--web')
        print(f'관제 도메인 {args.domain}에서 준비 중입니다. READY 표시를 기다리세요.', flush=True)
        fleet = start(cmd)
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
