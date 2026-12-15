"""Summarize observed task completions, time without a goal and reporting gaps."""

import argparse
import csv
from collections import defaultdict
import math
from pathlib import Path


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
    done = {e['task'] for e in events if e['status'] == 'completed'}
    previous = {}
    wait = defaultdict(float)
    gap = defaultdict(float)
    offset = defaultdict(float)
    with (folder / 'states.csv').open() as f:
        for row in csv.DictReader(f):
            name = row['robot']
            last = previous.get(name, row)
            dt = float(row['t_s']) - float(last['t_s'])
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
    duration = float(events[-1]['t_s']) - float(events[0]['t_s'])
    if len(done) == total and duration > 0:
        print(f'first event to last completion: {duration:.1f}s, '
              f'{len(done)*60/duration:.2f} tasks/min')


if __name__ == '__main__':
    main()
