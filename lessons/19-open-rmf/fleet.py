"""Lesson 19: one EasyFullControl fleet, with either local or Nav2 drives."""

import argparse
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

ROOT = Path(__file__).resolve().parent
GRAPH = ROOT / 'config/graph.yaml'
FLEET = ROOT / 'config/fleet.yaml'


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('mock', 'gazebo', 'nav2'), default='mock')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--robots', type=int, choices=range(1, 5))
    selection.add_argument('--names', nargs='+', choices=[f'waffle{i}' for i in range(1, 5)],
                           help='Nav2 only: select named Pi bringups and verify their identities')
    parser.add_argument('--domains', type=int, nargs='+', help='one ROS domain per Waffle')
    parser.add_argument('--graph', type=Path, default=GRAPH)
    parser.add_argument('--web', action='store_true', help='connect to local Open-RMF Web')
    parser.add_argument('--enable-motion', action='store_true',
                        help='nav2 only: join RMF and allow goals after preflight')
    parser.add_argument('--drop-once', metavar='ROBOT', help='mock only: omit reports for 4s')
    args = parser.parse_args()
    args.verify_identity = args.names is not None
    if args.verify_identity:
        if args.mode != 'nav2' or args.domains:
            parser.error('--names requires --mode nav2 and selects its own domains')
        if len(set(args.names)) != len(args.names):
            parser.error('each robot name must be unique')
        from waffle_identity import DOMAINS
        if os.environ.get('WAFFLE_NAME') or int(os.environ.get('ROS_DOMAIN_ID', '0')) in DOMAINS.values():
            parser.error('use a separate RMF terminal: source ../../tools/waffle_env.bash rmf')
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
        args.domains = args.domains or list(range(51, 51+args.robots))
        rmf_domain = int(os.environ.get('ROS_DOMAIN_ID', '0'))
        if (len(args.domains) != args.robots or len(set(args.domains)) != args.robots
                or rmf_domain in args.domains or min(args.domains) < 0):
            parser.error('use distinct non-negative domains for RMF and each robot')
        if args.enable_motion and (args.graph.resolve() == GRAPH
                                   or yaml.safe_load(args.graph.read_text())
                                   == yaml.safe_load(GRAPH.read_text())):
            parser.error('supply a surveyed --graph for Nav2 motion, not the example')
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
    if ([v[2] for v in vertices] != [v[2] for v in reference['vertices']]
            or graph['lanes'] != reference['lanes']):
        raise ValueError('Keep the lesson graph topology and labels. Edit only x and y.')
    points = [tuple(map(float, v[:2])) for v in vertices]
    if len(set(points)) != len(points) or not all(math.isfinite(x) for p in points for x in p):
        raise ValueError('Each graph waypoint must have distinct, finite coordinates')
    if template == GRAPH20:
        validate_arena(graph)
    return points[:4]


class Robot:
    def __init__(self, name, drive):
        self.name, self.drive = name, drive
        self.events = SimpleQueue()
        self.execution = None
        self.goal = self.task = ''
        self.stopping = self.gap = False

    def state(self):
        return easy.RobotState('L1', list(self.drive.pose), 1.0)

    def register(self, fleet, config):
        # RMF invokes these on its worker. Copy the destination before returning.
        callbacks = easy.RobotCallbacks(
            lambda dest, cmd: self.events.put(('go', cmd, dest.map,
                                               tuple(map(float, dest.position)), dest.name)),
            lambda activity: self.events.put(('stop', activity)),
            lambda category, desc, cmd: self.events.put(('unsupported', category)))
        cfg = config.get_known_robot_configuration(self.name)
        self.handle = fleet.add_robot(self.name, self.state(), cfg, callbacks)
        if self.handle is None:
            raise RuntimeError(f'Cannot register {self.name} on the graph')

    def clear(self):
        self.execution, self.goal = None, ''
        if self.drive.busy:
            self.drive.cancel()
            self.stopping = True

    def receive(self):
        while True:
            try:
                event = self.events.get_nowait()
            except Empty:
                break
            kind, obj, *args = event
            if kind == 'stop':
                if self.execution and self.execution.identifier.is_same(obj):
                    self.clear()
            elif kind == 'go':
                level, target, label = args
                if level != 'L1' or not all(map(math.isfinite, target)):
                    raise RuntimeError(f'{self.name}: invalid destination {level} {target}')
                if obj.okay():
                    self.clear()
                    self.execution, self.target = obj, target
                    self.goal = label or f'{target[0]:.2f},{target[1]:.2f}'
            else:
                raise RuntimeError(f'Unsupported action {obj}')
        if self.execution and not self.execution.okay():
            self.clear()

        update = self.handle.more()
        if update is not None:
            self.task = update.current_task_id() or ''
            if self.gap != self.drive.stale:
                # Withhold NEW bids, keep the current task and its owner.
                self.gap = self.drive.stale
                commission = update.commission()
                commission.accept_dispatched_tasks = not self.gap
                commission.accept_direct_tasks = not self.gap
                update.set_commission(commission)

    def advance(self, guard=None):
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
            if (guard and math.dist(self.drive.pose[:2], self.target[:2]) <= .045 and
                    abs(math.remainder(self.drive.pose[2]-self.target[2], math.tau)) <= .08):
                arrived = True
            elif guard is None or guard.acquire(self, self.target):
                self.drive.start(self.target)
        self.handle.update(self.state(), cmd.identifier if cmd and not self.stopping else None)
        if arrived and cmd and cmd.okay():
            cmd.finished()
            self.execution, self.goal = None, ''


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
    homes = [all_homes[int(name[-1]) - 1] for name in args.names]
    fleet_path = ARENA / 'fleet.yaml' if args.arena else FLEET
    limits = yaml.safe_load(fleet_path.read_text())['rmf_fleet']['limits']
    check = {'tolerance': 0.08} if args.arena else {}
    robots = []
    if args.mode == 'gazebo':
        from gazebo_robot import GazeboRobot, World
        world = World(args.names)
        files.callback(world.close)
        world.wait()
    for i, name in enumerate(args.names):
        if args.mode == 'nav2':
            from nav2_robot import Nav2Robot
            drive = Nav2Robot(name, args.domains[i], verify_identity=args.verify_identity)
            files.callback(drive.close)
        elif args.mode == 'gazebo' and args.arena:
            from nav2_robot import Nav2Robot
            drive = Nav2Robot(name, 80 + int(name[-1]), world=world)
            files.callback(drive.close)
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
        if not args.enable_motion:
            print('Read-only preflight complete. No goals sent.')
            return

    config = easy.FleetConfiguration.from_config_files(str(fleet_path), str(args.graph))
    if config is None:
        raise RuntimeError('Invalid RMF fleet or graph')
    config.server_uri = 'ws://127.0.0.1:8000/_internal' if args.web else None
    node = rclpy.create_node('waffle_lesson19')
    files.callback(node.destroy_node)
    if args.web:
        from web_map import publish_map
        publish_map(node, args.graph)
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
    fleet = adapter.add_easy_fleet(config)
    if fleet is None:
        raise RuntimeError('Cannot create waffle fleet')
    end = time.monotonic() + 8
    while log.heartbeat is None and time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
    if log.heartbeat is None or node.count_publishers('/mutex_group_states') != 1:
        raise RuntimeError('Expected exactly one mutex_group_supervisor')
    if args.mode == 'nav2':
        preflight(robots, homes, True, **check)
    for robot in robots:
        robot.register(fleet, config)

    guard = None
    if args.arena:
        from arena_guard import ArenaGuard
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
        next_tick = time.monotonic() + 0.1
        if time.monotonic() - log.heartbeat > 6 or node.count_publishers('/mutex_group_states') != 1:
            raise RuntimeError('Mutex supervisor unavailable or duplicated')
        if node.count_publishers('/fleet_states') > 1:
            raise RuntimeError('Multiple fleet publishers in this lesson domain')
        owners = {}
        for robot in robots:
            robot.drive.read()
            robot.receive()
            if robot.task and owners.setdefault(robot.task, robot.name) != robot.name:
                raise RuntimeError(f'Duplicate active task {robot.task}: '
                                   f'{owners[robot.task]} / {robot.name}')
        if guard:
            guard.check()
        for robot in robots:
            robot.advance(guard)
        log.sample(robots)
        if not ready and all(r.handle.more() is not None for r in robots):
            ready = True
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
