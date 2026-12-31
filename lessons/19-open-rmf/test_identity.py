"""Offline regression checks. Source the rebuilt overlay and lesson env.bash first."""
from contextlib import ExitStack, redirect_stderr
from io import StringIO
import os
import pty
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from launch import LaunchContext
import yaml

import fleet
from waffle_identity import check_publisher, configure_robot, DOMAINS, RMF_DOMAIN, team_domains


# 환경을 불러온 뒤 python3 -m unittest -v test_identity로 검사합니다. 기체를 띄우지 않고 입력 조합을 검증합니다.
class IdentityTest(unittest.TestCase):
    def configured(self, argument='', **env):
        with patch.dict(os.environ, env, clear=True):
            context = LaunchContext()
            context.launch_configurations['robot_name'] = argument
            name, actions = configure_robot(context)
            for action in actions:
                action.execute(context)
            return name, os.environ.get('ROS_DOMAIN_ID')

    # 브링업과 Nav2에서 같은 이름을 선택했을 때 같은 도메인으로 해석되는지 확인합니다.
    def test_bringup_and_navigation(self):
        for i in range(1, 5):
            name = f'waffle{i}'
            expected = (name, str(DOMAINS[name]))
            self.assertEqual(self.configured(name), expected)
            self.assertEqual(self.configured(WAFFLE_NAME=name), expected)
        self.assertEqual(self.configured(ROS_DOMAIN_ID='42'), ('', '42'))

    def test_six_teams_have_distinct_domains(self):
        seen = set()
        for i, first in enumerate((51, 35, 39, 43, 47, 55), start=1):
            rmf, robots = team_domains(str(i))
            self.assertEqual(rmf, 28 + i)
            self.assertEqual(list(robots.values()), list(range(first, first+4)))
            seen.update([rmf, *robots.values()])
        self.assertEqual(len(seen), 30)
        self.assertTrue(seen.isdisjoint([19, *range(61, 67), *range(81, 85)]))

    def test_team_range(self):
        for invalid in ('0', '7', '', '01', 'two'):
            with self.assertRaises(ValueError):
                team_domains(invalid)

    def test_reject_duplicate_before_discovery(self):
        import fcntl
        root = Path(__file__).resolve().parents[2]
        main = run_path(str(root / 'tools/nav2_session.py'))['main']
        domain = str(DOMAINS['waffle1'])
        with TemporaryDirectory() as home, patch.dict(
                os.environ, ROS_HOME=home, WAFFLE_NAME='waffle1', ROS_DOMAIN_ID=domain):
            with (Path(home) / f'waffle-nav2-{domain}.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                with patch('subprocess.run', side_effect=AssertionError('DDS called too early')):
                    with self.assertRaisesRegex(SystemExit, '기존 P2'):
                        main([str(root / 'lessons/20-task-allocation/arena/arena_1216_final.yaml')])

    def test_basic_driver_launch(self):
        bringup = Path(__file__).resolve().parents[2] / 'turtlebot3_manipulation_bringup'
        start = run_path(str(bringup / 'launch/base.launch.py'))['start']
        with patch.dict(os.environ, WAFFLE_NAME='waffle1', ROS_DOMAIN_ID=str(DOMAINS['waffle1'])):
            context = LaunchContext()
            context.launch_configurations.update(robot_name='', lidar_port='/unused', opencr_port='/unused')
            from launch_ros.actions import Node
            # launch 설명만 생성하며 시리얼 포트나 모터에 연결하지 않습니다.
            with self.assertRaisesRegex(ValueError, 'OpenCR'):
                start(context)
            # 가상 터미널 두 쌍으로 동일한 포트의 중복 지정도 검사합니다.
            for key in ('opencr_port', 'lidar_port'):
                master, slave = pty.openpty()
                self.addCleanup(os.close, master)
                self.addCleanup(os.close, slave)
                context.launch_configurations[key] = os.ttyname(slave)
            self.assertEqual(sum(isinstance(action, Node) for action in start(context)), 4)
            context.launch_configurations['lidar_port'] = context.launch_configurations['opencr_port']
            with self.assertRaisesRegex(ValueError, '서로 달라야'):
                start(context)

    def test_navigation_configuration(self):
        root = Path(__file__).resolve().parents[2]
        check = run_path(str(root / 'tools/check_navigation.py'))['check_nav']
        path = root / 'turtlebot3_manipulation_bringup/config/nav2.yaml'
        check(path)
        with TemporaryDirectory() as temp:
            broken = Path(temp) / 'bad.yaml'
            broken.write_text(path.read_text().replace('consider_footprint: true', 'consider_footprint: false'))
            with self.assertRaises(ValueError):
                check(broken)
            broken.write_text('amcl: {}')
            with self.assertRaises(ValueError):
                check(broken)

    def test_conflicts(self):
        with self.assertRaises(ValueError):
            self.configured('waffle1', WAFFLE_NAME='waffle2')
        with self.assertRaises(ValueError):
            self.configured('waffle1', ROS_DOMAIN_ID=str(DOMAINS['waffle2']))
        with self.assertRaises(ValueError):
            self.configured(WAFFLE_NAME='waffle5')

    # 한 컴퓨터에서 여러 Nav2가 동작하므로 AMCL 위치 파일이 기체마다 달라야 합니다.
    def test_nav2_pose_files_are_private_to_each_robot(self):
        bringup = Path(__file__).resolve().parents[2] / 'turtlebot3_manipulation_bringup'
        configure = run_path(str(bringup / 'launch/navigation.launch.py'))['configure_navigation']
        source = str(bringup / 'config/nav2.yaml')
        cases = [(name, False) for name in DOMAINS] + [('', False), ('waffle1', True)]
        with TemporaryDirectory() as home:
            for name, simulated in cases:
                env = {'ROS_HOME': home, 'WAFFLE_NAME': name}
                with self.subTest(name=name, simulated=simulated), patch.dict(os.environ, env, clear=True):
                    context = LaunchContext()
                    context.launch_configurations.update(robot_name='', use_sim_time=str(simulated))
                    for action in configure(context, source):
                        action.execute(context)
                    path = context.launch_configurations['waffle_nav2_params']
                    if simulated or not name:
                        self.assertEqual(path, source)
                        continue
                    self.assertNotEqual(path, source)
                    self.addCleanup(Path(path).unlink)
                    params = yaml.safe_load(Path(path).read_text())['amcl']['ros__parameters']
                    expected = Path(home) / f'{name}_amcl_pose.yaml'
                    self.assertEqual(Path(params['saved_pose_filepath']), expected)
                    self.assertIs(params['initialize_at_saved_pose'], False)
                    self.assertEqual(params['base_frame_id'], 'base_footprint')

    # 이름이 다른 발행자 또는 중복 발행자를 정상 기체로 등록하지 않는지 검사합니다.
    def test_description_publishers(self):
        a = SimpleNamespace(node_name='waffle3_state_publisher')
        b = SimpleNamespace(node_name='waffle2_state_publisher')
        check_publisher('waffle3', [a])
        for writers in ([], [a, a], [b], [a, b]):
            with self.assertRaises(RuntimeError):
                check_publisher('waffle3', writers)

    def parse(self, *args):
        with patch('sys.argv', ['fleet.py', *args]), patch.dict(os.environ, {'ROS_DOMAIN_ID': str(RMF_DOMAIN)}):
            os.environ.pop('WAFFLE_NAME', None)
            return fleet.options()

    # 일부 기체만 골라도 실제 번호에 해당하는 출발점과 연결되는지 확인합니다.
    def test_selection_and_preflight_homes(self):
        import nav2_robot
        chosen = ['waffle4', 'waffle2']
        args = self.parse('--mode', 'nav2', '--names', *chosen)
        self.assertEqual(args.domains, [DOMAINS[n] for n in chosen])
        with ExitStack() as stack:
            drive = stack.enter_context(patch.object(nav2_robot, 'Nav2Robot'))
            preflight = stack.enter_context(patch.object(fleet, 'preflight'))
            fleet.run(args, stack)
            drive.assert_any_call('waffle4', DOMAINS['waffle4'], verify_identity=True)
            drive.assert_any_call('waffle2', DOMAINS['waffle2'], verify_identity=True)
            homes = fleet.load_homes(fleet.GRAPH)
            self.assertEqual(preflight.call_args.args[1:], ([homes[3], homes[1]], False))
        self.assertEqual(self.parse().names, ['waffle1', 'waffle2'])
        self.assertEqual(self.parse('--mode', 'nav2', '--robots', '1', '--domains', '61').domains, [61])

    def test_refuse_invalid_selections_and_example_motion(self):
        for flags in ('--names waffle1', '--mode nav2 --names waffle1 waffle1',
                      '--mode nav2 --names waffle5', '--mode nav2 --names waffle4 --robots 1',
                      '--mode nav2 --names waffle2 --domains 51',
                      '--mode nav2 --names waffle3 --enable-motion'):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                self.parse(*flags.split())


if __name__ == '__main__':
    unittest.main()
