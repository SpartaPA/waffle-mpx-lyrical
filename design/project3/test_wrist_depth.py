"""ROS 2 tests for wrist camera options and depth validation. No devices required."""
import json
from pathlib import Path
from runpy import run_path
import struct
import unittest

from sensor_msgs.msg import Image

from check_wrist_depth import report, sample_mm

BRINGUP = Path(__file__).resolve().parents[2] / 'turtlebot3_manipulation_bringup'
CONFIG = BRINGUP / 'config'
camera_options = run_path(str(BRINGUP / 'launch/robot.launch.py'))['camera_options']


class CameraOptionsTest(unittest.TestCase):
    def test_default_and_stereo_unchanged(self):
        for project3 in ('false', 'true'):
            for stereo in ('true', 'false'):
                options = camera_options(CONFIG, 'hardware', project3, stereo, 'false')
                self.assertNotIn('json_file_path', options)
                self.assertEqual(options['depth_module.depth_profile'], '640,480,30')
                self.assertEqual(options['rgb_camera.color_profile'], '640,480,30')
                self.assertEqual(options['enable_infra1'], stereo)

    def test_near_only_for_wrist_hardware(self):
        for mode, project3, stereo in [('isaac', 'true', 'false'), ('mock', 'true', 'false'),
                                       ('hardware', 'false', 'false'), ('hardware', 'true', 'true')]:
            with self.assertRaises(ValueError):
                camera_options(CONFIG, mode, project3, stereo, 'true')
        options = camera_options(CONFIG, 'hardware', 'true', 'false', 'true')
        self.assertEqual(options['depth_module.depth_profile'], '424,240,30')
        self.assertEqual(options['rgb_camera.color_profile'], '1280,720,30')
        self.assertEqual(options['align_depth.enable'], 'true')
        for path, shift in [(Path(options['json_file_path']), '48'), (CONFIG / 'd435_reset_shift.json', '0')]:
            self.assertEqual(json.loads(path.read_text()), {'aux-param-disparityshift': shift})


class DepthTest(unittest.TestCase):
    def test_padded_rows_both_endiannesses(self):
        for big in (0, 1):
            fmt = '>5Hxx' if big else '<5Hxx'
            row = struct.pack(fmt, 0, 96, 100, 100, 102)
            frame = Image(height=5, width=5, step=12, encoding='16UC1', data=row * 5, is_bigendian=big)
            self.assertEqual(sample_mm(frame, 2, 2), 100)
            with self.assertRaises(ValueError):
                sample_mm(frame, 1, 2)
            frame.data = bytes(60)
            self.assertIsNone(sample_mm(frame, 2, 2))
            frame.encoding = '32FC1'
            with self.assertRaises(ValueError):
                sample_mm(frame, 2, 2)

    def test_missing_unstable_and_wrong_range(self):
        self.assertTrue(report([100] * 27 + [None] * 3, 100))
        self.assertFalse(report([100] * 26 + [None] * 4, 100))
        self.assertFalse(report([None] * 30, None))
        self.assertFalse(report([85, 115] * 15, 100))
        self.assertFalse(report([250] * 30, 100))


if __name__ == '__main__':
    unittest.main()
