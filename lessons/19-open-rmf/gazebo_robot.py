"""Gazebo Jetty differential drive. Only simulation topics are used here."""

import math
import time

from gz.msgs.pose_v_pb2 import Pose_V
from gz.msgs.twist_pb2 import Twist
from gz.transport import Node


class World:
    topic = '/world/lesson19/dynamic_pose/info'

    def __init__(self, names):
        self.node = Node()
        self.poses = {}
        self.names = set(names)
        if not self.node.subscribe(Pose_V, self.topic, self.receive):
            raise RuntimeError(f'Cannot subscribe to {self.topic}')

    def receive(self, msg):
        now = time.monotonic()
        for model in msg.pose:
            if model.name not in self.names:
                continue
            p, q = model.position, model.orientation
            yaw = math.atan2(2*(q.w*q.z + q.x*q.y), 1 - 2*(q.y*q.y + q.z*q.z))
            self.poses[model.name] = ((p.x, p.y, yaw), now)

    def wait(self):
        end = time.monotonic() + 40
        while self.names - self.poses.keys():
            if time.monotonic() >= end:
                raise RuntimeError('Missing Gazebo poses. Check GZ_PARTITION and press Play.')
            time.sleep(0.1)

    def close(self):
        self.node.unsubscribe(self.topic)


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
        heading = target_yaw if at_point else math.atan2(gy-y, gx-x)
        error = math.remainder(heading-yaw, 2*math.pi)
        if at_point and abs(error) < 0.04:
            self.cancel()
            return True
        speed = 0.0 if at_point or abs(error) > 0.18 else min(self.speed, 2.0*distance)
        self.command(speed, max(-self.spin, min(3.0*error, self.spin)))
        return False
