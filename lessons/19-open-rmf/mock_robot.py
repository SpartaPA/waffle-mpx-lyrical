"""Kinematic differential drive. The only task and traffic planner is Open-RMF."""

import math
import time


def turn(angle, target, step):
    error = math.remainder(target - angle, 2 * math.pi)
    return angle + max(-step, min(error, step)), abs(error) <= step


class MockRobot:
    def __init__(self, home, limits, drop_once):
        self.pose = (*home, 0.0)
        self.actual = self.pose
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
        dt = min(now - self.last, 0.2)
        self.last = now
        if self.target:
            x, y, yaw = self.actual
            gx, gy, gyaw = self.target
            distance = math.hypot(gx-x, gy-y)
            if distance > 1e-6:
                yaw, aligned = turn(yaw, math.atan2(gy-y, gx-x), self.spin * dt)
                if aligned:
                    step = min(distance, self.speed * dt)
                    x += step * math.cos(yaw)
                    y += step * math.sin(yaw)
                    if self.drop_once:
                        self.drop_once = False
                        self.resume = now + 4
            else:
                yaw, _ = turn(yaw, gyaw, self.spin * dt)
            self.actual = (x, y, yaw)

        # Keep the local drive running while withholding observations from RMF.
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
