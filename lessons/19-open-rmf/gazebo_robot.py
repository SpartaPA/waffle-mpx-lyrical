"""Gazebo Jetty differential drive. Only simulation topics are used here."""

import math
import time

from gz.msgs.pose_v_pb2 import Pose_V
from gz.msgs.twist_pb2 import Twist
from gz.transport import Node


# 두 월드가 공유하는 Gazebo 위치 수신기입니다. world 이름은 20강에서도 lesson19입니다.
class World:
    topic = '/world/lesson19/dynamic_pose/info'

    def __init__(self, names):
        self.node = Node()
        self.poses = {}
        self.names = set(names)
        if not self.node.subscribe(Pose_V, self.topic, self.receive):
            raise RuntimeError(f'Cannot subscribe to {self.topic}')

    # 동적 위치 메시지에서 이번 실습에 등록된 모델만 골라 수신 시각과 함께 저장합니다.
    def receive(self, msg):
        now = time.monotonic()
        for model in msg.pose:
            if model.name not in self.names:
                continue
            p, q = model.position, model.orientation
            yaw = math.atan2(2*(q.w*q.z + q.x*q.y), 1 - 2*(q.y*q.y + q.z*q.z))
            self.poses[model.name] = ((p.x, p.y, yaw), now)

    # 월드가 모든 기체의 첫 위치를 보낼 때까지 기다립니다. 이 단계가 실패하면 Gazebo 출력을 확인하세요.
    def wait(self):
        end = time.monotonic() + 40
        while self.names - self.poses.keys():
            if time.monotonic() >= end:
                raise RuntimeError('Missing Gazebo poses. Check GZ_PARTITION and press Play.')
            time.sleep(0.1)

    def close(self):
        self.node.unsubscribe(self.topic)


# 아래 직접 구동기는 19강 기본 월드 전용입니다. 20강에서는 nav2_robot.py와 arena_bridge.py를 확인하세요.
class GazeboRobot:
    def __init__(self, world, name, limits):
        self.world = world
        self.name = name
        self.publisher = world.node.advertise(f'/model/{name}/cmd_vel', Twist)
        self.speed = limits['linear'][0]
        self.spin = limits['angular'][0]
        self.target = None
        self.read()

    @property
    def busy(self):
        return self.target is not None

    def start(self, target):
        self.target = target

    # 전진 속도와 회전 속도를 한 기체의 모델 토픽으로 보냅니다.
    def command(self, linear, angular):
        cmd = Twist()
        cmd.linear.x = linear
        cmd.angular.z = angular
        self.publisher.publish(cmd)

    def cancel(self):
        self.target = None
        self.command(0.0, 0.0)

    def read(self):
        self.pose, stamp = self.world.poses[self.name]
        self.age = time.monotonic() - stamp
        self.stale = self.age > 1.0

    def poll(self):
        if not self.busy:
            return False
        if self.stale:
            self.command(0.0, 0.0)
            return False
        x, y, yaw = self.pose
        gx, gy, target_yaw = self.target
        distance = math.hypot(gx-x, gy-y)
        at_point = distance < 0.035
        # 이동 중에는 목적지를 바라보고 도착 지점에서는 최종 방향을 맞춥니다. atan2 결과는 rad 단위입니다.
        heading = target_yaw if at_point else math.atan2(gy-y, gx-x)
        error = math.remainder(heading-yaw, 2*math.pi)
        if at_point and abs(error) < 0.04:
            self.cancel()
            return True
        # 방향 오차가 크면 전진을 멈추고 목표 가까이에서는 남은 거리에 비례해 감속합니다.
        speed = 0.0 if at_point or abs(error) > 0.18 else min(self.speed, 2.0*distance)
        self.command(speed, max(-self.spin, min(3.0*error, self.spin)))
        return False
