"""Gate commands into shared junctions using observed poses and active Nav2 goals."""
# 정체되면 states.csv의 phase, goal, claimant_C 등 예약 정보와 nav2.csv의 send 시점을 함께 보세요.
# 아래 거리는 기체 중심과 구간을 기준으로 한 m 값입니다. 대기 시간을 줄이려고 보호 기준을 낮추지 마세요.

import math

from arena_map import clearance, wall_boxes


# 점 p에서 선분 a→b까지의 최단 거리입니다. u는 선분 위에서 가장 가까운 점의 비율입니다.
def distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    u = ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / max(1.e-12, dx*dx+dy*dy)
    # 선분 밖으로 투영되면 0 또는 1로 잘라 더 가까운 끝점을 사용합니다.
    u = min(1., max(0., u))
    return math.hypot(a[0]+u*dx-p[0], a[1]+u*dy-p[1])


# 두 선분이 교차하면 간격은 0입니다. 그 외에는 각 끝점에서 상대 선분까지의 거리 중 최솟값을 구합니다.
def gap(a, b, c, d):
    def side(u, v, w):
        return (v[0]-u[0])*(w[1]-u[1]) - (v[1]-u[1])*(w[0]-u[0])
    if side(a,b,c)*side(a,b,d) < 0 and side(c,d,a)*side(c,d,b) < 0:
        return 0.
    return min(distance(a,c,d), distance(b,c,d), distance(c,a,b), distance(d,a,b))


class ArenaGuard:
    def __init__(self, robots):
        self.robots = robots
        self.walls = list(wall_boxes())
        # 기체를 키로, 허가한 구간의 (시작점, 끝점)을 값으로 저장합니다.
        self.active = {}

    # 현재 위치 검사입니다. RuntimeError가 나면 fleet.py가 루프를 종료하고 진행 중인 목표의 취소를 요청합니다.
    def check(self):
        for i, robot in enumerate(self.robots):
            p = robot.drive.pose[:2]
            # 벽까지 거리 0.265 m 미만, 선분 이탈 0.14 m 초과, 두 기체 중심 간격 0.54 m 미만을 각각 검사합니다.
            if clearance(*p, self.walls) < .265:
                raise RuntimeError(f'{robot.name} wall clearance below arena limit')
            if robot in self.active and distance(p, *self.active[robot]) > .14:
                raise RuntimeError(f'{robot.name} left the assigned lane')
            # [:i]로 앞서 확인한 기체만 꺼냅니다. 같은 두 기체를 양쪽에서 반복 검사하지 않습니다.
            for other in self.robots[:i]:
                if math.dist(p, other.drive.pose[:2]) < .54:
                    raise RuntimeError(f'{robot.name} too close to {other.name}')

    # 새 구간을 보내기 전의 진입 검사입니다. False이면 이 기체만 이번 전송을 보류하고 다음 주기에 재검사합니다.
    def acquire(self, robot, target):
        a, b = robot.drive.pose[:2], target[:2]
        for other in self.robots:
            if other == robot:
                continue
            c = other.drive.pose[:2]
            # 상대가 이동 중이면 현재 위치부터 목표까지, 정지 중이면 현재 위치 한 점과 비교합니다.
            d = self.active[other][1] if other in self.active else c
            # 두 예정 구간의 최단 간격이 0.61 m보다 작으면 동시 진입을 미룹니다. 현재 중심 거리만으로 결정하지 않습니다.
            if gap(a, b, c, d) < .61:
                return False
        # 최대 1 cm 간격으로 양 끝을 포함해 직선 구간을 검사합니다. ceil은 소수점 이하를 올립니다.
        steps = max(1, math.ceil(math.dist(a,b)/.01))
        for i in range(steps+1):
            p = [u+(v-u)*i/steps for u, v in zip(a,b)]
            if clearance(*p, self.walls) < .27:
                raise RuntimeError(f'{robot.name} target cuts through a wall')
        # 모든 검사를 통과한 구간만 등록합니다. 운행을 마치면 fleet.py가 active 목록에서 제거합니다.
        self.active[robot] = (a, b)
        return True
