"""22강 상태 공유 규칙. 시간 단위는 ms, 좌표 단위는 m입니다."""
import heapq
import json
import math
from pathlib import Path
import runpy

LAB = Path(__file__).resolve().parents[1] / "physical-ai"
MODES = ('normal', 'delay', 'loss', 'duplicate', 'reverse', 'odom', 'auto')
# 첫 번째 열은 구간이 끝나는 시각입니다. auto에서는 지연 후 정상 구간을 두어 복구를 구별합니다.
TIMELINE = [(3000, 'normal'), (8000, 'delay'), (11000, 'normal'),
            (15000, 'loss'), (18000, 'normal'), (21000, 'duplicate'),
            (24000, 'reverse'), (26000, 'odom')]


def load_policy(path):
    # run_path는 직접 작성한 로컬 파일에만 사용합니다. 웹에서 코드나 경로를 받지 않습니다.
    if not path.is_file():
        raise SystemExit('physical-ai에서 python3 lab.py 22를 먼저 실행하세요. 원본 실험은 --starter를 붙입니다.')
    solve = runpy.run_path(str(path))['solve']
    cases = json.loads((LAB / 'tests/cases/22.json').read_text())
    score = sum(solve(**case['inputs']) == case['expected'] for case in cases)
    return solve, f'{score}/{len(cases)}'


class Radio:
    """가상 송신기 하나. sleep으로 다른 기체를 멈추지 않고 전송 예정 시각을 정렬합니다."""
    def __init__(self):
        self.seq = 0
        self.queue = []
        self.mode = 'normal'
        self.sent = self.lost = 0
        self.set_mode('normal', 0)

    def set_mode(self, mode, now, delay=800, duration=4000):
        if mode not in MODES or type(delay) is not int or not 0 <= delay <= 2000:
            raise ValueError('송신 방식 또는 지연 값 오류')
        if type(duration) is not int or not 1000 <= duration <= 15000:
            raise ValueError('실험 시간은 1~15초입니다.')
        self.start, self.delay = now, delay
        self.plan = TIMELINE if mode == 'auto' else ([] if mode == 'normal' else [(duration, mode)])
        # 수동 변경은 직전 실험의 아직 전송되지 않은 패킷을 취소합니다.
        self.queue.clear()
        self.advance(now)

    def advance(self, now):
        self.mode = next((m for end, m in self.plan if now-self.start < end), 'normal')

    def remaining(self, now):
        return max(0, self.start + self.plan[-1][0] - now) if self.plan else 0

    def schedule(self, now, pose, session, name):
        self.seq += 1
        if self.mode == 'loss':
            self.lost += 1
            return
        # 이 실습의 ArenaBridge는 map→odom이 항등 변환입니다. 실물에는 그대로 적용하지 않습니다.
        packet = dict(session=session, robot=name, seq=self.seq, stamp=now, mode=self.mode,
                      x=pose['x'], y=pose['y'], yaw=pose['yaw'], phase=pose['phase'],
                      frame='odom' if self.mode == 'odom' else 'map')
        wait = self.delay if self.mode == 'delay' else 0
        if self.mode == 'reverse' and self.seq % 3 == 0:
            wait = 260  # 10 Hz에서 두 개의 더 최신 보고가 먼저 도착합니다.
        heapq.heappush(self.queue, (now+wait, self.seq, packet))
        if self.mode == 'duplicate':
            heapq.heappush(self.queue, (now+30, self.seq, packet))

    def due(self, now):
        while self.queue and self.queue[0][0] <= now:
            self.sent += 1
            yield heapq.heappop(self.queue)[2]


class Link:
    """수신기 한 대가 특정 이웃 한 대에 대해 기억하는 상태. 네 대면 12개입니다."""
    def __init__(self):
        self.last = None
        self.rx = self.delay = None
        self.accepted = self.rejected = 0
        self.decision = '-'

    def receive(self, packet, now, solve):
        delay = now - packet['stamp']
        name, seq = packet['robot'], packet['seq']
        # 학생 함수는 매번 빈 딕셔너리로 시작합니다. 마지막 채택 순번을 한 행으로
        # 먼저 전달하면 전체 주행 이력 없이도 두 패킷의 중복과 역순을 검사할 수 있습니다.
        rows = []
        if self.last:
            rows.append([name, self.last['seq'], 0, 'map'])
        rows.append([name, seq, delay, packet['frame']])
        expected = [[r[0], r[1]] for r in rows]
        result = solve(rows)
        if not isinstance(result, list) or result not in (expected, expected[:-1]):
            raise ValueError('solve는 기존 채택 목록 또는 새 행을 추가한 목록을 반환해야 합니다.')
        self.rx, self.delay = now, delay
        if result == expected:
            self.last = packet
            self.accepted += 1
            self.decision = 'accept'
        else:
            self.rejected += 1
            self.decision = 'reject'
        return self.decision

    def snapshot(self, now, pose):
        silence = None if self.rx is None else now - self.rx
        age = None if self.last is None else now - self.last['stamp']
        # 수신이 끊긴 시간과 마지막 유효 좌표의 나이를 별도로 계산합니다.
        if self.rx is None:
            status = 'INIT'
        elif silence >= 1200:
            status = 'GAP'
        elif age is None or age > 500:
            status = 'STALE'
        else:
            status = 'LIVE'
        error = None
        if self.last and pose:
            error = round(math.hypot(self.last['x']-pose['x'], self.last['y']-pose['y']), 3)
        return dict(status=status, age=age, silence=silence, delay=self.delay, decision=self.decision,
                    ok=self.accepted, reject=self.rejected, last=self.last, error=error)
