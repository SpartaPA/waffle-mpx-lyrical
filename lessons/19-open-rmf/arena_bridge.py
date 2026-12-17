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


# 가상 기체 한 대에 하나씩 생성합니다. Nav2는 ROS 도메인으로, Gazebo 모델은 토픽 이름으로 구분합니다.
class ArenaBridge:
    def __init__(self, node, world, name):
        self.node, self.world, self.name = node, world, name
        self.last_scan = 0.
        self.previous = None
        self.last_cmd = 0.0
        self.enabled = False
        self.sent = 0
        # 예를 들어 81번 도메인의 /cmd_vel은 Gazebo의 /model/waffle1/cmd_vel로 전달됩니다.
        prefix = '/model/' + name
        self.drive = world.node.advertise(prefix + '/cmd_vel', Twist)
        self.lidar = node.create_publisher(LaserScan, '/scan', qos_profile_sensor_data)
        self.odom = node.create_publisher(Odometry, '/odom', 10)
        self.dynamic = TransformBroadcaster(node)
        self.fixed = StaticTransformBroadcaster(node)
        # 모의 실습은 map과 odom을 일치시키고 Gazebo 위치를 사용합니다. 실기체의 AMCL 초기화는 별도입니다.
        self.fixed.sendTransform([self.static('map', 'odom'), self.static('base_footprint', 'base_link'),
                                  self.static('base_link', 'laser', .178)])
        node.create_subscription(TwistStamped, '/cmd_vel', self.velocity, 5)
        # 0.033초 주기로 위치 갱신을 시도합니다. 스캔 발행 간격은 publish 안에서 따로 확인합니다.
        self.timer = node.create_timer(.033, self.publish)

    def static(self, parent, child, z=0.0):
        tf = TransformStamped()
        tf.header.frame_id, tf.child_frame_id = parent, child
        tf.header.stamp = self.node.get_clock().now().to_msg()
        tf.transform.translation.z = z
        tf.transform.rotation.w = 1.0
        return tf

    # 스캔과 모든 기체의 위치 시각을 확인합니다. 오래된 데이터로 상대 위치를 추정하지 않습니다.
    def fresh(self):
        now = time.monotonic()
        return now - self.last_scan < .5 and all(
            now - p[1] < .4 for p in self.world.poses.values())

    def velocity(self, msg):
        # 운동 명령에서 전진 속도(m/s)와 회전 속도(rad/s)를 꺼냅니다. 값이 유효하지 않으면 기본값 0을 보냅니다.
        v, w = msg.twist.linear.x, msg.twist.angular.z
        cmd = Twist()
        if self.enabled and self.fresh() and math.isfinite(v) and math.isfinite(w):
            # 브리지의 마지막 제한입니다. Nav2의 목표 속도는 arena/nav2.yaml에서 설정하세요.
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
        # 명령이 0.35초 넘게 끊기거나 위치·스캔 갱신이 늦으면 속도 0을 보냅니다.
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
        # 연속 위치의 차이를 기체 전방으로 투영하고 시간 차이로 나눠 속도를 계산합니다.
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
            # 리스트 컴프리헨션의 if로 자기 자신을 뺀 뒤 나머지 기체를 모의 라이다 계산에 전달합니다.
            scan.ranges = scan_ranges(pose, [p for name, (p, _) in self.world.poses.items()
                                             if name != self.name])
            self.lidar.publish(scan)
            self.last_scan = now

    def close(self):
        self.stop()
        print(f'{self.name} Nav2 cmd_vel samples={self.sent}', flush=True)
