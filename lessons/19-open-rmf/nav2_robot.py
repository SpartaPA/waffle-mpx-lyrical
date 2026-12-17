"""One independent ROS domain per physical Waffle. Only the executor handles I/O."""

# 20강에서는 Gazebo와 실기체 모두 이 클래스를 씁니다. 시뮬레이션에서만 world와 브리지가 제공됩니다.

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
        # 기체 하나마다 서로 다른 ROS Context를 만듭니다. /navigate_to_pose의 이름이 같아도 domain_id로 구별합니다.
        self.context = Context()
        self.context.init(args=[], domain_id=domain)
        self.node = Node(f'{name}_rmf_bridge', context=self.context)
        self.buffer = Buffer(node=self.node)
        self.listener = TransformListener(self.buffer, self.node)
        # ActionClient가 해당 기체의 Nav2 서버로 한 구간 목표를 보냅니다.
        self.client = ActionClient(self.node, NavigateToPose, '/navigate_to_pose')
        self.active_goals = False
        self.node.create_subscription(GoalStatusArray, '/navigate_to_pose/_action/status',
                                      self.status, qos_profile_action_status_default)
        self.bridge = None
        # 시뮬레이션에서만 위치·스캔·속도 명령을 Gazebo와 연결합니다.
        if world is not None:
            from arena_bridge import ArenaBridge
            self.bridge = ArenaBridge(self.node, world, name)
        self.executor = SingleThreadedExecutor(context=self.context)
        self.executor.add_node(self.node)
        # 별도 스레드가 응답을 처리합니다. 한 기체가 응답을 기다리는 동안 다른 기체도 주행할 수 있습니다.
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()
        self.pending = self.handle = self.result = self.cancel_request = None
        self.cancelling = False
        self.deadline = 0.0

    # 수신한 지도와 경기장 원본을 비교합니다. 파일 이름만 같아도 원점이나 격자가 다르면 검사를 통과하지 못합니다.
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
        # 위치와 스캔이 언제 갱신됐는지 확인합니다. age 값의 단위는 초입니다.
        if self.bridge and not self.bridge.fresh():
            now = time.monotonic()
            age = now - self.bridge.world.poses[self.bridge.name][1]
            laser = now-self.bridge.last_scan if self.bridge.last_scan else -1
            raise RuntimeError(f'Gazebo pose age={age:.2f} lidar age={laser:.2f}')
        # 실기체는 도메인에 보이는 robot_description 발행자의 이름까지 확인합니다.
        if self.identity:
            from waffle_identity import check_publisher
            check_publisher(self.identity, self.node.get_publishers_info_by_topic('/robot_description'))
        # 목표 상태 발행자가 하나이고 액션 서버가 준비됐는지 모두 확인합니다. 0개가 계속 보이면 도메인을 확인하세요.
        count = self.node.count_publishers('/navigate_to_pose/_action/status')
        if count != 1 or not self.client.server_is_ready():
            raise RuntimeError(f'domain {self.domain}: NavigateToPose not ready '
                               f'or ambiguous ({count} status publishers)')
        try:
            # Time()은 가장 최근 변환을 요청합니다. map에서 본 base_link의 자세가 RMF에 보고할 위치입니다.
            tf = self.buffer.lookup_transform('map', 'base_link', Time())
        except TransformException as exc:
            raise RuntimeError(f'domain {self.domain}: {exc}') from exc

        stamp = tf.header.stamp
        # 나노초에 10의 -9승을 곱해 초로 맞춘 후 TF 시각이 너무 오래됐는지 검사합니다.
        self.age = self.node.get_clock().now().nanoseconds * 1e-9 - (
            stamp.sec + stamp.nanosec * 1e-9)
        if not -0.5 <= self.age <= 2.0:
            raise RuntimeError(f'domain {self.domain}: TF age {self.age:.2f}s')
        p, q = tf.transform.translation, tf.transform.rotation
        yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
        self.pose = (p.x, p.y, yaw)
        if not all(map(math.isfinite, self.pose)):
            raise RuntimeError(f'domain {self.domain}: non-finite TF')

    # @property를 붙여 busy() 대신 drive.busy로 상태를 읽습니다.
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
        # 평면 회전각 yaw(rad)를 쿼터니언의 z, w 성분으로 바꿉니다.
        pose.orientation.z, pose.orientation.w = math.sin(yaw/2), math.cos(yaw/2)
        self.cancelling = False
        self.deadline = time.monotonic() + 120
        self.destination = (x, y, yaw)
        # 비동기 요청입니다. pending은 접수 여부를 기다리고, 접수 후 result가 주행 결과를 기다립니다.
        self.pending = self.client.send_goal_async(goal)
        if self.log_action:
            self.log_action(self, 'send')
        if self.bridge:
            self.bridge.enabled = True
            print(f'NAV2 {self.domain} SEND {x:.3f} {y:.3f} {yaw:.3f}', flush=True)

    # 목표가 접수되기 전이라도 취소 의사를 기억합니다. 핸들이 도착하면 취소 요청을 보냅니다.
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
        # done()으로 응답이 준비됐는지 먼저 확인해 주 루프를 막지 않습니다.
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

        # nav2.csv에서 같은 domain의 send와 result를 연결하세요. 상태 4에 오류 0이면 성공, 상태 5는 취소입니다.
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

        # 구간 수행 제한은 120초, 취소 확인은 5초입니다. RMF 입찰 시간과 별개입니다.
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
