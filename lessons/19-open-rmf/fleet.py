"""Lesson 19: one EasyFullControl fleet, with either local or Nav2 drives."""

# 실행 흐름은 options → run → register → receive → advance입니다. demo.py가 이 파일을 시작합니다.
# 20강의 그래프와 계획 속도는 ../20-task-allocation/arena/에서 읽습니다. 담당자와 주행 결과는 runs/에 기록합니다.

import argparse
import json
from contextlib import ExitStack
import math
import os
from pathlib import Path
from queue import Empty, SimpleQueue
import signal
import time

import rclpy
from rclpy.signals import SignalHandlerOptions
import rmf_adapter
import rmf_adapter.easy_full_control as easy
import yaml

from mock_robot import MockRobot
from record import Recorder
from arena_map import ARENA, GRAPH20, is_arena, validate_arena

# 19강 기본 경로입니다. 20강에서 어떤 설정을 읽을지는 run()의 fleet_path를 확인하세요.
ROOT = Path(__file__).resolve().parent
GRAPH = ROOT / 'config/graph.yaml'
FLEET = ROOT / 'config/fleet.yaml'


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    # mock은 좌표 계산, gazebo는 모의 물리, nav2는 실기체 연결입니다. 20강 Gazebo도 내부에서 Nav2를 사용합니다.
    parser.add_argument('--mode', choices=('mock', 'gazebo', 'nav2'), default='mock')
    # 서로 배타적인 선택입니다. --robots는 대수, --names는 실제 등록할 이름 목록입니다.
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--robots', type=int, choices=range(1, 5))
    selection.add_argument('--names', nargs='+', choices=[f'waffle{i}' for i in range(1, 5)],
                           help='Nav2 only: select named Pi bringups and verify their identities')
    parser.add_argument('--domains', type=int, nargs='+', help='one ROS domain per Waffle')
    parser.add_argument('--graph', type=Path, default=GRAPH)
    parser.add_argument('--web', action='store_true', help='connect to local Open-RMF Web')
    # 실기체를 점검할 때는 이 옵션을 생략합니다. 아래 preflight 후 주행 권한 없이 종료됩니다.
    parser.add_argument('--enable-motion', action='store_true',
                        help='nav2 only: join RMF and allow goals after preflight')
    parser.add_argument('--drop-once', metavar='ROBOT', help='mock only: omit reports for 4s')
    args = parser.parse_args()
    # --names를 쓰면 이름 중복과 로봇별 도메인을 검사합니다. 관제용 셸에는 WAFFLE_NAME이 없어야 합니다.
    args.verify_identity = args.names is not None
    if args.verify_identity:
        if args.mode != 'nav2' or args.domains:
            parser.error('--names requires --mode nav2 and selects its own domains')
        if len(set(args.names)) != len(args.names):
            parser.error('each robot name must be unique')
        from waffle_identity import DOMAINS, RMF_DOMAIN
        current = int(os.environ.get('ROS_DOMAIN_ID', '0'))
        if (os.environ.get('WAFFLE_NAME') or current in DOMAINS.values()
                or ('WAFFLE_TEAM' in os.environ and current != RMF_DOMAIN)):
            parser.error('use a separate RMF terminal: source ../../tools/waffle_env.bash rmf')
        # 입력 순서대로 이름을 도메인에 매핑합니다. 예를 들어 waffle3만 골라도 waffle3의 도메인을 씁니다.
        args.domains = [DOMAINS[name] for name in args.names]
        args.robots = len(args.names)
    else:
        args.robots = args.robots or 2
        args.names = [f'waffle{i+1}' for i in range(args.robots)]
    if args.drop_once and args.mode != 'mock':
        parser.error('--drop-once is mock only')
    if args.mode != 'nav2':
        if args.mode == 'gazebo' and args.graph.resolve() not in (GRAPH, GRAPH20):
            parser.error('Select a bundled Gazebo graph')
        if args.enable_motion or args.domains:
            parser.error('--domains and --enable-motion require --mode nav2')
        if args.drop_once and args.drop_once not in args.names:
            parser.error('--drop-once must identify an active robot')
    else:
        if not args.domains:
            if int(os.environ.get('WAFFLE_TEAM', '1')) != 1:
                parser.error('Select this team’s physical robots using --names')
            args.domains = list(range(51, 51 + args.robots))
        rmf_domain = int(os.environ.get('ROS_DOMAIN_ID', '0'))
        # set은 중복을 하나로 줄입니다. 대수와 개수가 다르거나 관제 도메인이 섞여 있으면 시작하지 않습니다.
        if (len(args.domains) != args.robots or len(set(args.domains)) != args.robots
                or rmf_domain in args.domains or min(args.domains) < 0):
            parser.error('use distinct non-negative domains for RMF and each robot')
        if args.enable_motion and (args.graph.resolve() == GRAPH
                                   or yaml.safe_load(args.graph.read_text())
                                   == yaml.safe_load(GRAPH.read_text())):
            parser.error('supply a surveyed --graph for Nav2 motion, not the example')
    # 그래프 내용으로 경기장 구성을 판별합니다. 실물 주행은 현장 좌표를 확인한 .site.yaml 사본이 필요합니다.
    level = yaml.safe_load(args.graph.read_text())['levels']['L1']
    args.arena = is_arena(level)
    if args.arena:
        if args.mode == 'mock':
            parser.error('Use the arena in Gazebo or with Nav2 hardware')
        if args.mode == 'nav2' and not args.verify_identity:
            parser.error('arena hardware requires --names and verified domain identities')
        if args.enable_motion and args.graph.resolve() == GRAPH20:
            parser.error('Check the venue in RViz and supply a field copy of the arena graph')
        if args.enable_motion and not args.graph.name.endswith('.site.yaml'):
            parser.error('Supply the checked arena graph as a .site.yaml file')
    return args


def load_homes(path):
    graph = yaml.safe_load(path.read_text())['levels']['L1']
    template = GRAPH20 if is_arena(graph) else GRAPH
    reference = yaml.safe_load(template.read_text())['levels']['L1']
    vertices = graph['vertices']
    # 정점의 속성과 차선은 원본과 같아야 합니다. 현장에서 조정할 수 있는 부분은 좌표 x, y입니다.
    if ([v[2] for v in vertices] != [v[2] for v in reference['vertices']]
            or graph['lanes'] != reference['lanes']):
        raise ValueError('Keep the lesson graph topology and labels. Edit only x and y.')
    # v[:2]로 x와 y만 자르고 map(float, ...)로 두 값을 숫자로 바꿉니다.
    points = [tuple(map(float, v[:2])) for v in vertices]
    if len(set(points)) != len(points) or not all(math.isfinite(x) for p in points for x in p):
        raise ValueError('Each graph waypoint must have distinct, finite coordinates')
    if template == GRAPH20:
        validate_arena(graph)
    return points[:4]


# 기체마다 독립된 객체를 만듭니다. self는 지금 처리하는 한 기체, drive는 그 기체의 주행 인터페이스입니다.
class Robot:
    def __init__(self, name, drive):
        self.name, self.drive = name, drive
        self.events = SimpleQueue()
        self.execution = None
        self.goal = self.task = ''
        self.stopping = self.gap = False

    def state(self):
        # 마지막 1.0은 고정 충전 비율입니다. 이 실습은 실측 배터리 잔량을 비용에 넣지 않습니다.
        return easy.RobotState('L1', list(self.drive.pose), 1.0)

    def register(self, fleet, config):
        # RMF invokes these on its worker. Copy the destination before returning.
        # lambda는 호출될 때 실행할 짧은 함수입니다. RMF가 지시한 이동·정지 이벤트를 큐에 넣고 주 루프에서 처리합니다.
        callbacks = easy.RobotCallbacks(
            lambda dest, cmd: self.events.put(('go', cmd, dest.map,
                                               tuple(map(float, dest.position)), dest.name)),
            lambda activity: self.events.put(('stop', activity)),
            lambda category, desc, cmd: self.events.put(('unsupported', category)))
        # fleet.yaml의 robots 키와 같은 이름으로 현재 위치 및 콜백을 등록합니다.
        cfg = config.get_known_robot_configuration(self.name)
        self.handle = fleet.add_robot(self.name, self.state(), cfg, callbacks)
        if self.handle is None:
            raise RuntimeError(f'Cannot register {self.name} on the graph')

    def clear(self):
        self.execution, self.goal = None, ''
        # 진행 중인 구간을 취소한 뒤 완료를 기다립니다. 취소 요청을 보낸 순간과 실제 정지는 구분합니다.
        if self.drive.busy:
            self.drive.cancel()
            self.stopping = True

    def receive(self):
        while True:
            try:
                event = self.events.get_nowait()
            except Empty:
                break
            # 앞의 두 항목은 kind와 obj로 받고 남은 항목을 *args로 모읍니다.
            kind, obj, *args = event
            if kind == 'stop':
                # 현재 구간의 ID와 일치하는 정지 요청만 적용해 이전 요청이 다음 구간을 취소하지 않도록 합니다.
                if self.execution and self.execution.identifier.is_same(obj):
                    self.clear()
            elif kind == 'go':
                level, target, label = args
                if level != 'L1' or not all(map(math.isfinite, target)):
                    raise RuntimeError(f'{self.name}: invalid destination {level} {target}')
                if obj.okay():
                    self.clear()
                    self.execution, self.target = obj, target
                    # 이름이 없는 중간 목표는 좌표로 표시됩니다. states.csv의 goal 열과 대조하세요.
                    self.goal = label or f'{target[0]:.2f},{target[1]:.2f}'
            else:
                raise RuntimeError(f'Unsupported action {obj}')
        if self.execution and not self.execution.okay():
            self.clear()

        update = self.handle.more()
        if update is not None:
            self.task = update.current_task_id() or ''
            # 상태 보고가 끊기면 새 작업의 배정을 막고 보고가 돌아오면 다시 허용합니다.
            if self.gap != self.drive.stale:
                # Withhold NEW bids, keep the current task and its owner.
                self.gap = self.drive.stale
                commission = update.commission()
                commission.accept_dispatched_tasks = not self.gap
                commission.accept_direct_tasks = not self.gap
                update.set_commission(commission)

    def advance(self, guard=None):
        # poll은 처리 중인 구간의 완료 여부를 돌려줍니다. 완료되면 아래에서 점유하던 구간을 해제합니다.
        arrived = self.drive.poll()
        if guard and not self.drive.busy:
            guard.active.pop(self, None)
        if self.stopping:
            self.stopping = self.drive.busy
        if self.drive.stale:
            return
        cmd = self.execution
        if cmd and not self.drive.busy and not arrived and cmd.okay():
            # A traffic negotiation may reissue the corner we just reached.
            # Honour turns, but don't start another Nav2 action for the same pose.
            # 이미 도착한 구간을 다시 보내지 않도록 위치(0.045 m)와 방향(0.08 rad)을 함께 확인합니다.
            # 이 값은 새 목표 전송 전 검사입니다. 주행 중 도착 판정은 Nav2의 goal checker가 수행합니다.
            if (guard and math.dist(self.drive.pose[:2], self.target[:2]) <= .045 and
                    abs(math.remainder(self.drive.pose[2]-self.target[2], math.tau)) <= .08):
                arrived = True
            # 진입 보류 시 drive.start를 건너뛰고 다음 주기에 다시 검사합니다. 다른 기체의 처리는 계속됩니다.
            elif guard is None or guard.acquire(self, self.target):
                self.drive.start(self.target)
        # 위치와 실행 ID를 RMF에 보고합니다. finished()는 유효한 구간이 성공했을 때만 호출합니다.
        self.handle.update(self.state(), cmd.identifier if cmd and not self.stopping else None)
        if arrived and cmd and cmd.okay():
            cmd.finished()
            self.execution, self.goal = None, ''


# 주행 전에 기체별 TF, 기존 목표, 출발점 오차를 확인합니다. 오류의 domain과 home_error를 먼저 보세요.
def preflight(robots, homes, require_home, tolerance=0.35, timeout=15):
    report_time = 0
    deadline = time.monotonic() + timeout
    while True:
        issues = []
        for robot, home in zip(robots, homes):
            drive = robot.drive
            try:
                drive.read()
            except RuntimeError as exc:
                issues.append(f'{robot.name} domain={drive.domain}: {exc}')
                continue
            distance = math.dist(drive.pose[:2], home)
            if drive.active_goals:
                issues.append(f'{robot.name}: existing NavigateToPose goal')
            if require_home and distance > tolerance:
                issues.append(f'{robot.name}: {distance:.2f}m from home (max {tolerance:.2f}m)')
        if not issues:
            break
        if time.monotonic() > report_time:
            print('CHECK ' + ' | '.join(issues), flush=True)
            report_time = time.monotonic() + 3
        if time.monotonic() >= deadline:
            raise RuntimeError('\n'.join(issues))
        time.sleep(0.2)
    for robot, home in zip(robots, homes):
        drive = robot.drive
        x, y, yaw = drive.pose
        print(f'{robot.name} domain={drive.domain} map=({x:.3f}, {y:.3f}, {yaw:.2f}) '
              f'age={drive.age:.2f}s home_error={math.dist((x, y), home):.2f}m')


# 종료 시 각 기체에 취소를 요청합니다. 확인 실패 메시지가 뜨면 해당 기체의 실제 상태를 확인하세요.
def cancel_all(robots):
    # Send every cancellation first, including requests still awaiting acceptance.
    outstanding = [r for r in robots if r.drive.busy]
    for robot in outstanding:
        try:
            robot.drive.cancel()
        except Exception as exc:
            print(f'{robot.name}: cancel failed: {exc}')
    end = time.monotonic() + 5
    while outstanding and time.monotonic() < end:
        for robot in outstanding.copy():
            try:
                robot.drive.poll()
                if not robot.drive.busy:
                    outstanding.remove(robot)
            except Exception as exc:
                print(f'{robot.name}: stop not confirmed: {exc}. Check robot immediately.')
                outstanding.remove(robot)
        time.sleep(0.05)
    for robot in outstanding:
        print(f'{robot.name}: stop not confirmed. Check robot immediately.')


def run(args, files):
    all_homes = load_homes(args.graph)
    # 이름 끝 한 글자로 출발점을 찾습니다. 예를 들어 waffle3은 목록의 2번 인덱스인 home3입니다.
    homes = [all_homes[int(name[-1]) - 1] for name in args.names]
    # 20강 RMF 파라미터는 arena/fleet.yaml, 19강 기본값은 config/fleet.yaml입니다.
    # 20강 Nav2의 제어 속도는 arena/nav2.yaml에 따로 있습니다. 실물에서는 real_nav2.bash가 일부를 덮어씁니다.
    fleet_path = ARENA / 'fleet.yaml' if args.arena else FLEET
    limits = yaml.safe_load(fleet_path.read_text())['rmf_fleet']['limits']
    # 경기장은 출발점 오차를 0.08 m 이내로 확인합니다. **check로 이름 있는 인자를 넘깁니다.
    check = {'tolerance': 0.08} if args.arena else {}
    robots = []
    if args.mode == 'gazebo':
        from gazebo_robot import GazeboRobot, World
        world = World(args.names)
        files.callback(world.close)
        world.wait()
    for i, name in enumerate(args.names):
        # 실물은 이미 실행한 각 Nav2에 연결합니다. 여기서 라즈베리파이에 Nav2를 설치하거나 실행하지 않습니다.
        if args.mode == 'nav2':
            from nav2_robot import Nav2Robot
            drive = Nav2Robot(name, args.domains[i], verify_identity=args.verify_identity)
            files.callback(drive.close)
        # 경기장 시뮬레이션에서는 waffle1~4를 81~84에 연결합니다. world를 넘기면 Gazebo 브리지가 붙습니다.
        elif args.mode == 'gazebo' and args.arena:
            from nav2_robot import Nav2Robot
            drive = Nav2Robot(name, 80 + int(name[-1]), world=world)
            files.callback(drive.close)
        # 19강 기본 Gazebo와 mock은 각각 자체 구동기에 limits를 전달합니다.
        elif args.mode == 'gazebo':
            drive = GazeboRobot(world, name, limits)
            files.callback(drive.cancel)
        else:
            drive = MockRobot(homes[i], limits, name == args.drop_once)
        if args.arena and args.mode in ('nav2', 'gazebo'):
            drive.expect_arena_map()
        robots.append(Robot(name, drive))
    if args.mode == 'gazebo' and args.arena:
        preflight(robots, homes, True, tolerance=.08, timeout=60)
    if args.mode == 'nav2':
        preflight(robots, homes, args.enable_motion, **check)
        # 실물 점검 전용 경로입니다. return으로 끝나므로 RMF 등록과 목표 전송 단계에 들어가지 않습니다.
        if not args.enable_motion:
            print('Read-only preflight complete. No goals sent.')
            return

    # 여기서 RMF가 플릿 특성과 경로 그래프를 함께 읽습니다. 파라미터를 바꾼 뒤에는 실행기를 재시작하세요.
    config = easy.FleetConfiguration.from_config_files(str(fleet_path), str(args.graph))
    if config is None:
        raise RuntimeError('Invalid RMF fleet or graph')
    config.server_uri = 'ws://127.0.0.1:8000/_internal' if args.web else None
    node = rclpy.create_node('waffle_lesson19')
    files.callback(node.destroy_node)
    if args.web:
        from web_map import publish_map
        publish_map(node, args.graph)
    # 작업 ID별 상태와 주행 표본을 기록합니다. 20강은 각 Nav2의 전송·결과 이벤트도 연결합니다.
    log = Recorder(node, args.graph, args.mode, files)
    if args.arena:
        for robot in robots:
            robot.drive.log_action = log.action
    adapter = rmf_adapter.Adapter.make('waffle_fleet_adapter')
    if adapter is None:
        raise RuntimeError('Start core.launch.py in this ROS domain first')
    adapter.start()
    files.callback(adapter.stop)
    time.sleep(1)
    # waffle 플릿 하나에 여러 기체를 등록합니다. 자동 배정 요청은 이 플릿의 계획에 따라 처리됩니다.
    # 학생용 solve()를 여기에 연결하지 않습니다. 예측과 실제 배정은 같은 목적지를 기준으로 대조하세요.
    # 기본 RMF 비용 계산 예시 (같은 우선순위의 일반 작업이 모두 배정된 계획)
    #   작업별 비용 = 예상 완료 시각 - 가장 이른 시작 가능 시각
    #   두 작업의 시작 가능 시각이 0초, 5초이고 완료 예정이 9초, 18초라면
    #   계획의 비용은 (9 - 0) + (18 - 5) = 22초입니다. 마지막 완료 시각은 18초입니다.
    # 이 계산은 RMF의 BinaryPriorityCostCalculator 내부에서 합니다. 여기서는 플릿을 등록합니다.
    fleet = adapter.add_easy_fleet(config)
    if fleet is None:
        raise RuntimeError('Cannot create waffle fleet')
    end = time.monotonic() + 8
    while log.heartbeat is None and time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
    # 공용 구간 관리자가 없거나 여러 개 보이면 관제 도메인을 확인하세요.
    if log.heartbeat is None or node.count_publishers('/mutex_group_states') != 1:
        raise RuntimeError('Expected exactly one mutex_group_supervisor')
    if args.mode == 'nav2':
        preflight(robots, homes, True, **check)
    for robot in robots:
        robot.register(fleet, config)

    guard = None
    if args.arena:
        from arena_guard import ArenaGuard
        # RMF의 구간 예약과 별도로 경기장 좌표와 기체 간격을 검사합니다.
        guard = ArenaGuard(robots)
    files.callback(cancel_all, robots)
    classroom = None
    if args.web and args.mode in ('mock', 'gazebo'):
        from classroom import Classroom
        classroom = Classroom(node, args, log)
        files.callback(classroom.close)
    ready = False
    next_tick = time.monotonic()
    while rclpy.ok():
        rclpy.spin_once(node, timeout_sec=max(0.0, next_tick - time.monotonic()))
        if time.monotonic() < next_tick:
            continue
        # 약 0.1초마다 아래 단계를 수행합니다. fleet.yaml의 상태 발행 주파수와 독립적입니다.
        next_tick = time.monotonic() + 0.1
        if time.monotonic() - log.heartbeat > 6 or node.count_publishers('/mutex_group_states') != 1:
            raise RuntimeError('Mutex supervisor unavailable or duplicated')
        if node.count_publishers('/fleet_states') > 1:
            raise RuntimeError('Multiple fleet publishers in this lesson domain')
        # 한 작업 ID를 두 기체가 동시에 보고하는지 검사한 뒤 전체 위치를 확인합니다.
        owners = {}
        for robot in robots:
            robot.drive.read()
            robot.receive()
            if robot.task and owners.setdefault(robot.task, robot.name) != robot.name:
                raise RuntimeError(f'Duplicate active task {robot.task}: '
                                   f'{owners[robot.task]} / {robot.name}')
        # 모든 기체의 최신 위치를 읽은 뒤 구간 진입을 판단합니다. check() 예외와 acquire() 대기는 동작이 다릅니다.
        if guard:
            guard.check()
        for robot in robots:
            robot.advance(guard)
        log.sample(robots)
        # all은 모든 기체의 등록 상태가 준비돼야 참입니다. 이때부터 작업을 요청하세요.
        if not ready and all(r.handle.more() is not None for r in robots):
            ready = True
            # 21강에서 새 회차의 관제 도메인과 기체 명단을 대조합니다.
            # 네 대가 준비되기 전에는 학생용 전송기가 이 파일을 찾을 수 없습니다.
            if args.arena and len(robots) == 4:
                session = dict(mode=args.mode, pid=os.getpid(), domain=node.context.get_domain_id(),
                               robots={r.name: r.drive.domain for r in robots})
                (log.folder / "session.json").write_text(json.dumps(session), encoding="utf-8")
            print('READY', args.mode, *args.names, flush=True)
        if classroom and ready:
            classroom.update()


def main():
    args = options()
    rclpy.init(args=[], signal_handler_options=SignalHandlerOptions.NO)
    rmf_adapter.init_rclcpp()
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        # 정상 종료와 예외 모두에서 등록된 정리 함수를 실행합니다. FLEET STOP 직전 오류에 원인이 표시됩니다.
        with ExitStack() as files:
            run(args, files)
    except KeyboardInterrupt:
        print('Stopping fleet')
    except RuntimeError as exc:
        raise SystemExit(f'FLEET STOP: {exc}') from exc
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
