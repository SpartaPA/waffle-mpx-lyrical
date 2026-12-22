"""실행한 회차의 통신 기록과 대응하는 RMF 기록을 읽습니다. ROS 없이도 실행됩니다."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
from math import dist
from pathlib import Path

from protocol import LAB, Link, load_policy

HERE = Path(__file__).resolve().parent


def read(folder, file):
    with (folder / file).open(newline='', encoding='utf-8') as stream:
        yield from csv.DictReader(stream)


def traffic(folder, solve=None):
    # 중복 모드의 첫 번째 전송과 역순 모드에서 정순으로 온 보고까지 오류로 세지 않습니다.
    receivers = defaultdict(Link)
    highest = defaultdict(int)
    counts = defaultdict(Counter)
    delays, lost, seen = [], Counter(), set()
    for p in read(folder, 'packets.csv'):
        src, dest = pair = p['sender'], p['receiver']
        if p['decision'] == 'drop':
            lost[src] += 1
            continue
        seen.add(pair)
        seq = int(p['seq'])
        if solve is not None:
            # 받지 못한 행은 위에서 건너뛰고 실제 수신 순서와 측정 지연을 그대로 사용합니다.
            now = int(p['t_ms'])
            packet = dict(robot=src, seq=seq, stamp=now-int(p['delay_ms']), frame=p['frame'])
            p['decision'] = receivers[pair].receive(packet, now, solve)
        if p['mode'] == 'delay':
            delays.append(int(p['delay_ms']))
            counts['지연'][p['decision']] += 1
        elif p['mode'] == 'duplicate' and seq == highest[pair]:
            counts['중복 사본'][p['decision']] += 1
        elif p['mode'] == 'reverse' and seq < highest[pair]:
            counts['역순 도착'][p['decision']] += 1
        elif p['mode'] == 'odom':
            counts['좌표계 오류'][p['decision']] += 1
        highest[pair] = max(highest[pair], seq)
    return seen, counts, delays, lost


def show_counts(counts):
    for label in ('지연', '중복 사본', '역순 도착', '좌표계 오류'):
        c = counts[label]
        print(f"{label}   채택 {c['accept']}건   거절 {c['reject']}건" if c else f'{label}   관측 없음')


def replay(folder):
    print(f'\n{folder.name}   같은 수신 기록을 두 함수에 적용합니다.')
    for source in ('starter', 'work'):
        solve, score = load_policy(LAB / source / '22.py')
        print(f'{source}/22.py   기본 시험 {score}')
        _, counts, _, _ = traffic(folder, solve)
        show_counts(counts)


def show_links(folder):
    seen, counts, delays, lost = traffic(folder)
    latest, gaps, restored, stale = {}, Counter(), Counter(), set()
    waiting = set()
    for e in read(folder, 'events.csv'):
        src, dest = pair = e['sender'], e['receiver']
        if dest == '*':
            continue
        event = latest[pair] = e['event']
        if event == 'STALE':
            stale.add(pair)
        if event == 'GAP' and pair not in waiting:
            gaps[src] += 1
            waiting.add(pair)
        if event == 'LIVE' and pair in waiting:
            restored[src] += 1
            waiting.remove(pair)
    live = sum(s == 'LIVE' for s in latest.values())
    print(f'수신 경로 {len(seen)}/12   마지막 정상 {live}/12   오래됨 경험 {len(stale)}개 경로')
    for src in sorted(set(lost) | set(gaps)):
        print(f'{src}   미전송 {lost[src]}건   수신기별 끊김 {gaps[src]}회   정상 복구 {restored[src]}회')
    if delays:
        print(f'지연 구간 실측 {min(delays)}~{max(delays)} ms')
    show_counts(counts)
    if (folder / 'samples.csv').is_file():
        peak = defaultdict(float)
        for row in read(folder, 'samples.csv'):
            if row['error_m'] and row['status'] in ('STALE', 'GAP'):
                key = row['sender'], row['status']
                peak[key] = max(peak[key], float(row['error_m']))
        for (src, status), error in sorted(peak.items()):
            print(f'{src}   {status} 중 최대 위치 차이 {error:.3f} m')
    if len(seen) != 12 or live != 12 or waiting:
        print('확인 필요   수신 경로가 부족하거나 마지막 상태가 정상이 아닙니다.')


def show_drive(folder):
    if not all((folder / f).exists() for f in ('tasks.csv', 'nav2.csv', 'states.csv')):
        print('주행 기록이 없어 통신 결과만 표시합니다.')
        return
    finished = {r['robot'] for r in read(folder, 'tasks.csv') if r['status'] == 'completed'}
    sent = success = 0
    for row in read(folder, 'nav2.csv'):
        sent += row['event'] == 'send'
        success += row['event'] == 'result' and row['status'] == '4' and row['error'] == '0'
    print(f'RMF 도착 {len(finished)}/4   Nav2 성공 {success}/{sent}구간')
    # 같은 시각에 기록한 네 대의 중심점만 비교합니다. 접촉 센서 측정값은 아닙니다.
    frames = defaultdict(dict)
    for row in read(folder, 'states.csv'):
        frames[row['t_s']][row['robot']] = (float(row['x']), float(row['y']))
    minimum = min((dist(a, b) for frame in frames.values() if len(frame) == 4
                   for a, b in combinations(frame.values(), 2)), default=None)
    if minimum is not None:
        print(f'기록상 최소 중심 간 거리 {minimum:.3f} m')
    if len(finished) != 4 or not sent or sent != success:
        print('주행이 진행 중이거나 미완료입니다. 터미널 A를 확인하세요.')


def report(folder):
    info = json.loads((folder / 'session.json').read_text())
    print(f"\n{folder.name}   {info['policy']}   기본 시험 {info['score']}")
    print(f"Gazebo 회차 {info['run']}")
    show_links(folder)
    show_drive(HERE.parent / '19-open-rmf/runs' / Path(info['run']).name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='*', type=Path, help='비교할 V2V LOG 폴더들. 생략하면 최신 회차')
    parser.add_argument('--replay', action='store_true', help='같은 기록으로 시작 코드와 내 코드 비교')
    args = parser.parse_args()
    folders = args.folders or sorted(p.parent for p in (HERE/'runs').glob('*/session.json'))[-1:]
    if not folders:
        raise SystemExit('기록이 없습니다. 터미널 B를 먼저 실행하세요.')
    for run in folders:
        try:
            if args.replay:
                replay(run)
            else:
                report(run)
        except (OSError, KeyError, ValueError, TypeError) as exc:
            raise SystemExit(f'{run} 기록을 확인하세요. {exc}') from exc
