"""Offline regression checks. Source the rebuilt overlay and lesson env.bash first."""
from contextlib import ExitStack, redirect_stderr
from io import StringIO
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from launch import LaunchContext

import fleet
from waffle_identity import check_publisher, configure_robot, DOMAINS


class IdentityTest(unittest.TestCase):
    def configured(self, argument='', **env):
        with patch.dict(os.environ, env, clear=True):
            context = LaunchContext()
            context.launch_configurations['robot_name'] = argument
            name, actions = configure_robot(context)
            for action in actions:
                action.execute(context)
            return name, os.environ.get('ROS_DOMAIN_ID')

    def test_bringup_and_navigation(self):
        for i in range(1, 5):
            name = f'waffle{i}'
            expected = (name, str(50 + i))
            self.assertEqual(self.configured(name), expected)
            self.assertEqual(self.configured(WAFFLE_NAME=name), expected)
        self.assertEqual(self.configured(ROS_DOMAIN_ID='42'), ('', '42'))

    def test_conflicts(self):
        with self.assertRaises(ValueError):
            self.configured('waffle1', WAFFLE_NAME='waffle2')
        with self.assertRaises(ValueError):
            self.configured('waffle1', ROS_DOMAIN_ID='52')
        with self.assertRaises(ValueError):
            self.configured(WAFFLE_NAME='waffle5')

    def test_description_publishers(self):
        a = SimpleNamespace(node_name='waffle3_state_publisher')
        b = SimpleNamespace(node_name='waffle2_state_publisher')
        check_publisher('waffle3', [a])
        for writers in ([], [a, a], [b], [a, b]):
            with self.assertRaises(RuntimeError):
                check_publisher('waffle3', writers)

    def parse(self, *args):
        with patch('sys.argv', ['fleet.py', *args]), patch.dict(os.environ, {'ROS_DOMAIN_ID': '29'}):
            os.environ.pop('WAFFLE_NAME', None)
            return fleet.options()

    def test_selection_and_preflight_homes(self):
        import nav2_robot
        chosen = ['waffle4', 'waffle2']
        args = self.parse('--mode', 'nav2', '--names', *chosen)
        self.assertEqual(args.domains, [DOMAINS[n] for n in chosen])
        with ExitStack() as stack:
            drive = stack.enter_context(patch.object(nav2_robot, 'Nav2Robot'))
            preflight = stack.enter_context(patch.object(fleet, 'preflight'))
            fleet.run(args, stack)
            drive.assert_any_call('waffle4', 54, verify_identity=True)
            drive.assert_any_call('waffle2', 52, verify_identity=True)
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
