"""Gate commands into shared junctions using observed poses and active Nav2 goals."""
import math

from arena_map import clearance, wall_boxes


def distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    u = ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / max(1.e-12, dx*dx+dy*dy)
    u = min(1., max(0., u))
    return math.hypot(a[0]+u*dx-p[0], a[1]+u*dy-p[1])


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
        self.active = {}

    def check(self):
        for i, robot in enumerate(self.robots):
            p = robot.drive.pose[:2]
            if clearance(*p, self.walls) < .265:
                raise RuntimeError(f'{robot.name} wall clearance below arena limit')
            if robot in self.active and distance(p, *self.active[robot]) > .14:
                raise RuntimeError(f'{robot.name} left the assigned lane')
            for other in self.robots[:i]:
                if math.dist(p, other.drive.pose[:2]) < .54:
                    raise RuntimeError(f'{robot.name} too close to {other.name}')

    def acquire(self, robot, target):
        a, b = robot.drive.pose[:2], target[:2]
        for other in self.robots:
            if other == robot:
                continue
            c = other.drive.pose[:2]
            d = self.active[other][1] if other in self.active else c
            if gap(a, b, c, d) < .61:
                return False
        steps = max(1, math.ceil(math.dist(a,b)/.01))
        for i in range(steps+1):
            p = [u+(v-u)*i/steps for u, v in zip(a,b)]
            if clearance(*p, self.walls) < .27:
                raise RuntimeError(f'{robot.name} target cuts through a wall')
        self.active[robot] = (a, b)
        return True
