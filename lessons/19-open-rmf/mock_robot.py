"""Kinematic differential drive. The only task and traffic planner is Open-RMF."""

import math
import time


# 19강 모의 주행은 ROS 센서 없이 좌표를 갱신합니다. remainder로 각도 차이를 한 바퀴 이내의 짧은 방향으로 구합니다.
def turn(angle, target, step):
    error = math.remainder(target - angle, 2 * math.pi)
    return angle + max(-step, min(error, step)), abs(error) <= step


class MockRobot:
    def __init__(self, home, limits, drop_once):
        # *home은 (x, y)를 펼칩니다. 여기에 초기 방향 0 rad를 더해 (x, y, yaw)를 만듭니다.
        self.pose = (*home, 0.0)
        self.actual = self.pose
        # linear와 angular의 첫 항목인 속도만 씁니다. 이 모형은 관성과 가속을 시뮬레이션하지 않습니다.
        self.speed = limits['linear'][0]
        self.spin = limits['angular'][0]
        self.target = None
        self.last = self.reported = time.monotonic()
        self.drop_once = drop_once
        self.resume = 0
        self.age = 0.0
        self.stale = False

    @property
    def busy(self):
        return self.target is not None

    def start(self, target):
        self.target = target

    def cancel(self):
        self.target = None

    def read(self):
        now = time.monotonic()
        # 갱신 간격 dt는 초 단위입니다. 루프가 늦어져도 한 번에 최대 0.2초만 이동합니다.
        dt = min(now - self.last, 0.2)
        self.last = now
        if self.target:
            x, y, yaw = self.actual
            gx, gy, gyaw = self.target
            distance = math.hypot(gx-x, gy-y)
            if distance > 1e-6:
                yaw, aligned = turn(yaw, math.atan2(gy-y, gx-x), self.spin * dt)
                if aligned:
                    # 이동량 = 속도 × 시간입니다. min으로 남은 거리보다 더 나아가지 않도록 합니다.
                    step = min(distance, self.speed * dt)
                    x += step * math.cos(yaw)
                    y += step * math.sin(yaw)
                    # 예를 들어 python3 demo.py --robots 2 --drop-once waffle1을 실행하고 1호기에 이동을 요청해 보세요.
                    if self.drop_once:
                        self.drop_once = False
                        self.resume = now + 4
            else:
                yaw, _ = turn(yaw, gyaw, self.spin * dt)
            self.actual = (x, y, yaw)

        # Keep the local drive running while withholding observations from RMF.
        # 4초 동안 actual은 계속 갱신되고 보고 위치 pose는 멈춥니다. 기록의 GAP 구간에서 두 위치를 비교하세요.
        self.stale = now < self.resume
        if not self.stale:
            self.pose, self.reported = self.actual, now
        self.age = now - self.reported

    def poll(self):
        if self.stale or not self.target:
            return False
        x, y, yaw = self.pose
        gx, gy, gyaw = self.target
        if (math.hypot(gx-x, gy-y) < 1e-6
                and abs(math.remainder(gyaw-yaw, 2 * math.pi)) < 1e-6):
            self.target = None
            return True
        return False
