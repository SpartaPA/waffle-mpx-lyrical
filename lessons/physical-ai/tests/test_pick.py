"""Fast tests for the controller contract and simulator scoring rules."""
import unittest
import hashlib
import json
from pathlib import Path
from isaac.replay import replay
from isaac import starter
from isaac.grade import Grade, check, grip, wheel_targets


def sample(**changes):
    values = dict(phase="pick", lift_m=.055, left_N=1., right_N=1., tip_gap_m=.012,
                  closed=True, base_x=-.01, base_y=0., load_x=.21, load_z=.105,
                  opening=False, inside=False, speed_m_s=0., angular_rad_s=0., jaw_m=-.001)
    return {**values, **changes}


class PickTests(unittest.TestCase):
    def test_recorded_simulations(self):
        evidence = Path(__file__).resolve().parents[1] / "isaac" / "evidence"
        for name in ("starter", "early", "parcel", "student", "can", "battery"):
            with self.subTest(run=name):
                folder = evidence / name
                result = json.loads((folder / "result.json").read_text())
                if name == "starter":
                    digest = hashlib.sha256((folder / "policy.py").read_bytes()).hexdigest()
                    self.assertEqual(result["policy_sha256"], digest)
                else:
                    digest = hashlib.sha256((folder / "trace.csv").read_bytes()).hexdigest()
                    self.assertEqual(result["trace_sha256"], digest)
                self.assertEqual(replay(folder)["success"], name not in ("starter", "early"))

    def test_timing(self):
        self.assertFalse(starter.pick(46)[1])
        self.assertEqual(starter.drive(-.5, 0, 0)[0], 0.)
        self.assertEqual(starter.ramp(4, 5, 8), 0.)
        self.assertEqual(starter.ramp(9, 5, 8), .5)
        self.assertEqual(starter.ramp(14, 5, 8), 1.)
        self.assertEqual(len(starter.place(0)), 4)

    def test_drive(self):
        v, w = -.08, 0.
        self.assertTrue(-.12 <= v < 0)
        self.assertEqual(wheel_targets(v, w), [v/.033, v/.033])
        for bad in (float("nan"), float("inf"), True, -1., 5., "0.1"):
            with self.assertRaises(ValueError):
                check(bad, 0., 1., "ratio")
        with self.assertRaises(ValueError):
            grip(1)
        with self.assertRaises(ValueError):
            wheel_targets(.45, 0)

    def test_no_false_grasp(self):
        for changes in ({"left_N": 0}, {"right_N": 0}, {"lift_m": .024},
                        {"tip_gap_m": .03}, {"closed": False}):
            grade = Grade(.52)
            for _ in range(60):
                grade.update(sample(**changes), 1/60)
            self.assertFalse(grade.picked)

    def transport(self, **changes):
        grade = Grade(.52)
        for _ in range(30):
            grade.update(sample(), 1/60)
        for i in range(601):
            grade.update(sample(**{**dict(phase="drive", base_x=-.01-.51*i/600, load_x=.21-.51*i/600),
                                   **changes}), 1/60)
        return grade

    def test_no_dragging_or_empty_robot(self):
        for case in ({"lift_m": .001}, {"right_N": 0.}, {"base_x": -.01}, {"load_x": .21}):
            self.assertFalse(self.transport(**case).delivered)

    def test_release_and_retract(self):
        for height, success in ((.011, True), (.085, False)):
            grade = self.transport()
            self.assertTrue(grade.delivered)
            drop = dict(phase="place", opening=True, load_z=height, inside=True, closed=False)
            grade.update(sample(**drop), 1/60)
            rest = sample(phase="place", inside=True, load_z=.01, closed=False, tip_gap_m=.06,
                          jaw_m=.012, left_N=0., right_N=0.)
            for _ in range(24):
                grade.update(rest, 1/60)
            self.assertFalse(grade.report("full")["success"])
            for _ in range(12):
                grade.update(rest, 1/60)
            self.assertEqual(grade.report("full")["success"], success)
            grade.update({**rest, "inside": False}, 1/60)
            self.assertFalse(grade.report("full")["success"])
