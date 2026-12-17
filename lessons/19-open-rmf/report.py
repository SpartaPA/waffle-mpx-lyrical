"""Summarize observed task completions, time without a goal and reporting gaps."""

import argparse
import csv
from collections import defaultdict
import math
from pathlib import Path


# python3 report.py example로 저장된 한 회차를 읽습니다. 폴더를 생략하면 최근 기록을 사용합니다.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', nargs='?', type=Path)
    args = parser.parse_args()
    folder = args.run or max((Path(__file__).parent / 'runs').glob('*/tasks.csv'),
                             default=Path('missing')).parent
    if not (folder / 'tasks.csv').is_file():
        parser.error('No run found. Supply a directory containing tasks.csv and states.csv')
    print(folder)
    with (folder / 'tasks.csv').open() as f:
        events = list(csv.DictReader(f))
    if not events:
        print('No tasks observed.')
        return
    # 집합으로 완료한 작업 ID의 중복을 없앱니다. 한 작업의 상태 전환을 여러 건으로 세지 않습니다.
    done = {e['task'] for e in events if e['status'] == 'completed'}
    previous = {}
    # defaultdict(float)는 처음 본 기체의 누적 시간을 0.0으로 시작합니다.
    wait = defaultdict(float)
    gap = defaultdict(float)
    offset = defaultdict(float)
    with (folder / 'states.csv').open() as f:
        for row in csv.DictReader(f):
            name = row['robot']
            last = previous.get(name, row)
            dt = float(row['t_s']) - float(last['t_s'])
            # 직전 표본이 WAIT이면 두 표본 사이를 대기로 셉니다. 보고가 끊긴 GAP은 별도 집계합니다.
            if last['phase'] == 'WAIT':
                wait[name] += dt
            elif last['phase'] == 'GAP':
                gap[name] += dt
                if last['mock_x']:
                    distance = math.hypot(float(last['x']) - float(last['mock_x']),
                                          float(last['y']) - float(last['mock_y']))
                    offset[name] = max(offset[name], distance)
            previous[name] = row
    print('robot       WAIT(s)   GAP(s)   peak mock offset(m)')
    for name in sorted(previous):
        print(f'{name:10} {wait[name]:7.1f} {gap[name]:8.1f} {offset[name]:19.2f}')
    total = len({e['task'] for e in events})
    print(f'completed: {len(done)}/{total}')
    # 첫 작업 이벤트와 마지막 이벤트의 시간 차입니다. 여러 기체가 동시에 기다린 시간의 합과 구분하세요.
    duration = float(events[-1]['t_s']) - float(events[0]['t_s'])
    if len(done) == total and duration > 0:
        print(f'first event to last completion: {duration:.1f}s, '
              f'{len(done)*60/duration:.2f} tasks/min')


if __name__ == '__main__':
    main()
