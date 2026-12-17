"""One Gazebo DiffDrive + lidar bridge per isolated Nav2 domain. No pose controller."""
import math
import time

from geometry_msgs.msg import TransformStamped, TwistStamped
from arena_scan import scan_ranges
from gz.msgs.twist_pb2 import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster


class ArenaBridge:
    def __init__(self, node, world, name):
        self.node, self.world, self.name = node, world, name
        self.last_scan = 0.
        self.previous = None
        self.last_cmd = 0.0
        self.enabled = False
        self.sent = 0
        prefix = '/model/' + name
        self.drive = world.node.advertise(prefix + '/cmd_vel', Twist)
        self.lidar = node.create_publisher(LaserScan, '/scan', qos_profile_sensor_data)
        self.odom = node.create_publisher(Odometry, '/odom', 10)
        self.dynamic = TransformBroadcaster(node)
        self.fixed = StaticTransformBroadcaster(node)
        self.fixed.sendTransform([self.static('map', 'odom'), self.static('base_footprint', 'base_link'),
                                  self.static('base_link', 'laser', .178)])
        node.create_subscription(TwistStamped, '/cmd_vel', self.velocity, 5)
        self.timer = node.create_timer(.033, self.publish)

    def static(self, parent, child, z=0.0):
        tf = TransformStamped()
        tf.header.frame_id, tf.child_frame_id = parent, child
        tf.header.stamp = self.node.get_clock().now().to_msg()
        tf.transform.translation.z = z
        tf.transform.rotation.w = 1.0
        return tf

    def fresh(self):
        now = time.monotonic()
        return now - self.last_scan < .5 and all(
            now - p[1] < .4 for p in self.world.poses.values())

    def velocity(self, msg):
        v, w = msg.twist.linear.x, msg.twist.angular.z
        cmd = Twist()
        if self.enabled and self.fresh() and math.isfinite(v) and math.isfinite(w):
            cmd.linear.x = max(0., min(.22, v))
            cmd.angular.z = min(.9, max(-.9, w))
            self.sent += 1
        self.drive.publish(cmd)
        self.last_cmd = time.monotonic()

    def stop(self):
        self.enabled = False
        self.drive.publish(Twist())

    def publish(self):
        now = time.monotonic()
        if not self.fresh() or now - self.last_cmd > .35:
            self.drive.publish(Twist())
        pose, stamp = self.world.poses[self.name]
        if now-stamp > .4:
            return
        x, y, yaw = pose
        tf = self.static('odom', 'base_footprint')
        tf.transform.translation.x, tf.transform.translation.y = x, y
        tf.transform.rotation.z = math.sin(yaw/2)
        tf.transform.rotation.w = math.cos(yaw/2)
        self.dynamic.sendTransform(tf)
        odom = Odometry()
        odom.header, odom.child_frame_id = tf.header, tf.child_frame_id
        odom.pose.pose.position.x, odom.pose.pose.position.y = x, y
        odom.pose.pose.orientation = tf.transform.rotation
        if self.previous and stamp > self.previous[1]:
            (px, py, a), t = self.previous
            odom.twist.twist.linear.x = ((x-px)*math.cos(yaw)+(y-py)*math.sin(yaw))/(stamp-t)
            odom.twist.twist.angular.z = math.remainder(yaw-a, math.tau)/(stamp-t)
        self.previous = pose, stamp
        self.odom.publish(odom)
        if now - self.last_scan >= .09:
            scan = LaserScan()
            scan.header.stamp = tf.header.stamp
            scan.header.frame_id = 'laser'
            scan.angle_min, scan.angle_increment = -math.pi, math.tau/360
            scan.angle_max = math.pi - scan.angle_increment
            scan.range_min, scan.range_max = .08, 5.
            scan.ranges = scan_ranges(pose, [p for name, (p, _) in self.world.poses.items()
                                             if name != self.name])
            self.lidar.publish(scan)
            self.last_scan = now

    def close(self):
        self.stop()
        print(f'{self.name} Nav2 cmd_vel samples={self.sent}', flush=True)
