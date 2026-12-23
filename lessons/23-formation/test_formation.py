"""주행하지 않는 23강 회귀 시험. 실행은 bash run.bash check 61."""
import copy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import formation as f


class FormationTest(unittest.TestCase):
    def setUp(self):
        self.goals = {n: f.places(f.GRAPH20)["goal" + k] for n, k in zip(f.NAMES, "1324")}
        self.ids = {n: "trip"+n for n in f.NAMES}
        self.complete = set(self.ids.items())
        self.group = {n: dict(x=p[0], y=p[1], phase="IDLE", task="", age_s=.1, unix_s=10)
                      for n, p in self.goals.items()}

    def count(self, limit=.08):
        rows = f.judge(self.group, self.goals, self.ids, self.complete, limit, now=10.2)
        return sum(r["ready"] for r in rows.values())

    def test_starter(self):
        solve, score = f.student(True)
        self.assertEqual(score, 1)
        self.assertFalse(f.valid(f.calculate(solve), 4))

    def test_timeline(self):
        rows = [dict(robot=n, task=t, t_s=10, status="underway") for n,t in self.ids.items()]
        rows += [dict(robot=n, task=t, t_s=20-i, status="completed")
                 for i,(n,t) in enumerate(self.ids.items())]
        rows.append(dict(robot="waffle1", task="home", t_s=100, status="completed"))
        with patch.object(f, "accepted", return_value=self.ids), patch.object(f.mission, "rows", return_value=rows):
            times = f.timeline(Path("demo"))
            self.assertEqual(times[0], ("waffle4", 7))
            self.assertEqual(times[-1], ("waffle1", 10))

    def test_target_guard(self):
        # 고정된 지도 지점을 이용해 배치 검사만 시험합니다.
        result = {n: dict(match=True, slot="goal"+k) for n, k in zip(f.NAMES, "1324")}
        self.assertTrue(f.valid(result, 4))
        self.assertFalse(f.valid(result, 3))
        wrong = copy.deepcopy(result)
        wrong["waffle2"]["slot"] = "goal4"
        self.assertFalse(f.valid(wrong, 4))
        self.assertFalse(f.valid({}, 4))

    def test_invalid_result(self):
        for xy in [[float("nan"), 3], [1], "x", None]:
            with self.assertRaises(ValueError):
                f.calculate(lambda *args: xy)

    def test_all_idle(self):
        self.assertEqual(self.count(), 4)

    def test_wait_for_last(self):
        self.group["waffle4"]["phase"] = "WAIT"
        self.assertEqual(self.count(), 3)

    def test_unconfirmed(self):
        self.complete.remove(("waffle1", self.ids["waffle1"]))
        self.complete.add(("waffle1", "another-trip"))
        self.assertEqual(self.count(), 3)

    def test_bad_age(self):
        self.group["waffle1"]["age_s"] = 3
        self.group["waffle2"]["unix_s"] = 7
        self.assertEqual(self.count(), 2)

    def test_threshold(self):
        self.group["waffle1"]["x"] += .03
        self.assertEqual(self.count(.08), 4)
        self.assertEqual(self.count(.02), 3)

    def test_task_still_assigned(self):
        self.group["waffle1"]["task"] = "not-released"
        self.assertEqual(self.count(), 3)

    def test_other_lesson(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "mission.json").write_text('{"policy": "keep"}')
            with self.assertRaises(ValueError):
                f.batch(folder)

    def test_no_send_twice(self):
        with patch.object(f, "batch", return_value={"policy": "formation23"}), \
                patch.object(f.urllib.request, "urlopen"), \
                patch.object(f.json, "load", return_value={"run": "test"}), \
                patch.object(f.mission, "dispatch") as dispatch:
            with self.assertRaises(ValueError):
                f.send(Path("test"), False, 0)
            dispatch.assert_not_called()

    def test_no_return_early(self):
        with tempfile.TemporaryDirectory() as d, \
                patch.object(f, "batch", return_value={"policy": "formation23"}), \
                patch.object(f.urllib.request, "urlopen"), \
                patch.object(f.json, "load", return_value={"run": Path(d).name}), \
                patch.object(f, "snapshot", return_value={"count": 3}), \
                patch.object(f.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                f.send(Path(d), True, 0)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
