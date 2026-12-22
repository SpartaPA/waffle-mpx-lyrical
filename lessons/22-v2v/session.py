"""기존 경기장의 살아 있는 Gazebo 회차만 선택합니다. 실기체는 연결하지 않습니다."""
import json
import os
from pathlib import Path
import sys
import time
import urllib.request

import yaml

HERE = Path(__file__).resolve().parent
RMF = HERE.parent / "19-open-rmf"
MISSION = HERE.parent / "21-reassignment"
sys.path.insert(0, str(MISSION))
sys.path.insert(0, str(RMF))
from arena_map import is_arena
import mission  # 21강과 같은 회차 검증, 주행 계획, 중복 요청 방지 사용

ROBOTS = {f"waffle{i}": 80 + i for i in range(1, 5)}


def active():
    folders = []
    for path in (RMF / 'runs').glob('*/session.json'):
        try:
            meta = json.loads(path.read_text())
            if meta['mode'] == 'gazebo' and meta['robots'] == ROBOTS:
                os.kill(meta['pid'], 0)
                # 재부팅으로 PID가 재사용됐다면 과거 회차를 제외합니다.
                if time.time() - (path.parent / 'states.csv').stat().st_mtime < 3:
                    graph = yaml.safe_load((path.parent / 'graph.yaml').read_text())
                    if is_arena(graph['levels']['L1']):
                        folders.append((path.parent, meta))
        except (OSError, ValueError, KeyError, TypeError, IndexError, yaml.YAMLError):
            continue
    return folders


def current():
    choices = active()
    if len(choices) != 1:
        raise SystemExit('같은 PC에 실행 중인 경기장이 한 개여야 합니다. A의 READY gazebo를 확인하세요.')
    folder, meta = choices[0]
    if (os.getenv('ROS_AUTOMATIC_DISCOVERY_RANGE') != 'LOCALHOST'
            or os.getenv('ROS_DOMAIN_ID') != str(meta['domain'])
            or meta['domain'] not in range(61, 67) or os.getenv('WAFFLE_NAME')):
        raise SystemExit('A와 같은 61~66번 관제 도메인에서 run.bash를 사용하세요.')
    return folder


def drive():
    folder = current()
    if (folder / 'mission.json').exists():
        raise SystemExit('이미 요청한 회차입니다. 완료 확인 후 A부터 새로 시작하세요.')
    try:
        with urllib.request.urlopen('http://127.0.0.1:3022/state', timeout=2) as response:
            state = json.load(response)
        if state['run'] != folder.name or not state['ready']:
            raise ValueError('다른 회차 또는 수신 준비 중')
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f'B의 READY V2V와 12개 연결을 확인하세요. {exc}') from exc
    # 학생 코드는 관측 복사본에만 적용합니다. 주행은 검증된 21강 기존 배정으로 고정합니다.
    script = str(MISSION / 'mission.py')
    os.execv(sys.executable, [sys.executable, script, 'keep', '--run', str(folder), '--send', 'gazebo'])


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        if active():
            raise SystemExit('이미 경기장이 실행 중입니다. 기존 A를 사용하세요.')
    elif sys.argv[1:] == ['drive']:
        drive()
    else:
        raise SystemExit('run.bash를 사용하세요.')
