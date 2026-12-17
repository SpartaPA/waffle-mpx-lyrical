"""One independent ROS domain per physical Waffle. Only the executor handles I/O."""

import math
import threading
import time

from action_msgs.msg import GoalStatus, GoalStatusArray
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_action_status_default
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener


class Nav2Robot:
    stale = False  # Missing feedback on hardware raises a fleet-wide fault.

    def __init__(self, name, domain, verify_identity=False, world=None):
        self.identity = name if verify_identity else None
        self.name = name
        self.log_action = None
        self.map_check = None
        self.domain = domain
        self.context = Context()
        self.context.init(args=[], domain_id=domain)
        self.node = Node(f'{name}_rmf_bridge', context=self.context)
        self.buffer = Buffer(node=self.node)
        self.listener = TransformListener(self.buffer, self.node)
        self.client = ActionClient(self.node, NavigateToPose, '/navigate_to_pose')
        self.active_goals = False
        self.node.create_subscription(GoalStatusArray, '/navigate_to_pose/_action/status',
                                      self.status, qos_profile_action_status_default)
        self.bridge = None
        if world is not None:
            from arena_bridge import ArenaBridge
            self.bridge = ArenaBridge(self.node, world, name)
        self.executor = SingleThreadedExecutor(context=self.context)
        self.executor.add_node(self.node)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()
        self.pending = self.handle = self.result = self.cancel_request = None
        self.cancelling = False
        self.deadline = 0.0

    def expect_arena_map(self):
        from nav_msgs.msg import OccupancyGrid
        from rclpy.qos import DurabilityPolicy, QoSProfile
        from arena_map import verify_map
        self.map_check = 'waiting for arena map'
        def receive_map(msg):
            self.map_check = verify_map(msg)
        self.node.create_subscription(OccupancyGrid, '/map', receive_map,
                                      QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))

    def status(self, msg):
        self.active_goals = any(
            item.status in (GoalStatus.STATUS_ACCEPTED, GoalStatus.STATUS_EXECUTING,
                            GoalStatus.STATUS_CANCELING) for item in msg.status_list)

    def read(self):
        if not self.thread.is_alive():
            raise RuntimeError(f'domain {self.domain}: executor stopped')
        if self.map_check:
            raise RuntimeError(self.map_check)
        if self.bridge and not self.bridge.fresh():
            now = time.monotonic()
            age = now - self.bridge.world.poses[self.bridge.name][1]
            laser = now-self.bridge.last_scan if self.bridge.last_scan else -1
            raise RuntimeError(f'Gazebo pose age={age:.2f} lidar age={laser:.2f}')
        if self.identity:
            from waffle_identity import check_publisher
            check_publisher(self.identity, self.node.get_publishers_info_by_topic('/robot_description'))
        count = self.node.count_publishers('/navigate_to_pose/_action/status')
        if count != 1 or not self.client.server_is_ready():
            raise RuntimeError(f'domain {self.domain}: NavigateToPose not ready '
                               f'or ambiguous ({count} status publishers)')
        try:
            tf = self.buffer.lookup_transform('map', 'base_link', Time())
        except TransformException as exc:
            raise RuntimeError(f'domain {self.domain}: {exc}') from exc

        stamp = tf.header.stamp
        self.age = self.node.get_clock().now().nanoseconds * 1e-9 - (
            stamp.sec + stamp.nanosec * 1e-9)
        if not -0.5 <= self.age <= 2.0:
            raise RuntimeError(f'domain {self.domain}: TF age {self.age:.2f}s')
        p, q = tf.transform.translation, tf.transform.rotation
        yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
        self.pose = (p.x, p.y, yaw)
        if not all(map(math.isfinite, self.pose)):
            raise RuntimeError(f'domain {self.domain}: non-finite TF')

    @property
    def busy(self):
        return self.pending is not None or self.handle is not None

    def start(self, target):
        if self.busy:
            raise RuntimeError('Previous Nav2 goal has not terminated')
        x, y, yaw = target
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.node.get_clock().now().to_msg()
        pose = goal.pose.pose
        pose.position.x, pose.position.y = x, y
        pose.orientation.z, pose.orientation.w = math.sin(yaw/2), math.cos(yaw/2)
        self.cancelling = False
        self.deadline = time.monotonic() + 120
        self.destination = (x, y, yaw)
        self.pending = self.client.send_goal_async(goal)
        if self.log_action:
            self.log_action(self, 'send')
        if self.bridge:
            self.bridge.enabled = True
            print(f'NAV2 {self.domain} SEND {x:.3f} {y:.3f} {yaw:.3f}', flush=True)

    def cancel(self):
        # Even an unacknowledged goal may have reached the robot.
        if self.bridge:
            self.bridge.stop()
        if self.busy and not self.cancelling:
            self.cancelling = True
            self.deadline = time.monotonic() + 5
        if self.handle is not None and self.cancel_request is None:
            self.cancel_request = self.handle.cancel_goal_async()

    def poll(self):
        """Return True only for a successful, still wanted goal."""
        if not self.busy:
            return False
        if self.pending is not None and self.pending.done():
            handle = self.pending.result()
            self.pending = None
            if not handle.accepted:
                if self.cancelling:
                    return False
                raise RuntimeError(f'domain {self.domain}: Nav2 goal rejected')
            self.handle = handle
            self.result = handle.get_result_async()
            if self.cancelling:
                self.cancel()

        if self.result is not None and self.result.done():
            reply = self.result.result()
            if self.log_action:
                self.log_action(self, 'result', reply.status, reply.result.error_code)
            if self.bridge:
                self.bridge.stop()
                print(f'NAV2 {self.domain} RESULT {reply.status} error={reply.result.error_code}', flush=True)
            self.handle = self.result = self.cancel_request = None
            if self.cancelling and reply.status in (
                    GoalStatus.STATUS_CANCELED, GoalStatus.STATUS_SUCCEEDED):
                return False
            if reply.status != GoalStatus.STATUS_SUCCEEDED or reply.result.error_code:
                raise RuntimeError(f'domain {self.domain}: Nav2 status={reply.status} '
                                   f'error={reply.result.error_code} {reply.result.error_msg}')
            return True

        if time.monotonic() > self.deadline:
            raise RuntimeError(f'domain {self.domain}: Nav2 goal/cancel timed out')
        return False

    def close(self):
        self.executor.shutdown()
        self.thread.join()
        if self.bridge:
            self.bridge.close()
        self.client.destroy()
        self.node.destroy_node()
        self.context.try_shutdown()
