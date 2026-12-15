"""Launch a PC-only lesson. Never creates a Nav2 client or assigns tasks."""

import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
COMPOSE = ['docker', 'compose', '-f', str(ROOT / 'web/compose.yaml')]


def shutdown(process):
    if process.poll() is None:
        process.send_signal(signal.SIGINT)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--robots', type=int, choices=range(1, 5), default=2)
    parser.add_argument('--web', action='store_true')
    parser.add_argument('--domain', type=int, default=19)
    parser.add_argument('--drop-once', metavar='ROBOT')
    args = parser.parse_args()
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
                parser.error('An existing lesson web session was found. Stop it first.')
            cleanup.callback(subprocess.run, COMPOSE + ['down'])
            subprocess.run(COMPOSE + ['up', '-d', '--wait'], check=True)
            print('Open-RMF Web   http://localhost:3000/robots', flush=True)

        core = start(['ros2', 'launch', str(ROOT / 'core.launch.py'),
                      'web:=' + str(args.web).lower()])
        time.sleep(2)
        cmd = [sys.executable, '-u', 'fleet.py', '--robots', str(args.robots)]
        if args.drop_once:
            cmd.extend(['--drop-once', args.drop_once])
        if args.web:
            cmd.append('--web')
        print(f'Mock domain {args.domain}. Wait for READY, then use task.py.', flush=True)
        fleet = start(cmd)
        while core.poll() is None and fleet.poll() is None:
            time.sleep(0.25)
        raise SystemExit(f'Lesson ended (core={core.poll()}, fleet={fleet.poll()})')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped mock lesson')
