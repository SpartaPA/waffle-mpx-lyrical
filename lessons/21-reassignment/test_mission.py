"""현장 기체나 ROS 노드를 시작하지 않고 배정, 기록, 전송 전 조건을 검사합니다."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

import mission
import results

EX = Path(__file__).parent / "example"


class Assignment(unittest.TestCase):
    def test_exchange(self):
        for owner in mission.NAMES:
            batch = mission.plan("student", 3, choose=lambda queue, cost: owner)
            jobs = {j["robot"]: j for j in batch["jobs"]}
            self.assertEqual(jobs[mission.NAMES[owner]]["order"], "J17")
            self.assertEqual(jobs["waffle1"]["target"], "goal" + str(mission.ORIGINAL[owner]))
            self.assertEqual(len(set(j["target"] for j in jobs.values())), 4)
            extra = sum(j["release"] for j in jobs.values()) - sum(mission.BACKLOG)
            self.assertEqual(extra, 0 if owner == "A" else 3)

    def test_plan_only(self):
        with patch("sys.argv", ["mission.py", "keep"]), patch("mission.dispatch") as send:
            with redirect_stdout(io.StringIO()):
                mission.main()
            send.assert_not_called()

    def test_requires_confirmation(self):
        with patch("sys.argv", ["mission.py", "keep", "--run", ".", "--send", "nav2"]):
            with self.assertRaises(SystemExit), patch("sys.stderr", io.StringIO()):
                mission.main()

    def test_recordings(self):
        with redirect_stdout(io.StringIO()):
            results.compare_runs(EX / "keep", EX / "student")
        for folder in ("keep", "student"):
            data = results.read_run(EX / folder)
            self.assertEqual(data["nav"][0], data["nav"][1])
            self.assertEqual(set(data["completed"]), {"J17", "J18", "J19", "J20"})

    def test_reverse(self):
        with self.assertRaises(ValueError):
            results.compare_runs(EX / "student", EX / "keep")

    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "record"
            shutil.copytree(EX / "keep", folder)
            log = folder / "sent.jsonl"
            log.write_text(log.read_text().splitlines()[0] + "\n" + log.read_text())
            with self.assertRaises(ValueError):
                results.read_run(folder)

    def test_existing_run(self):
        with patch("mission.preflight", return_value=0), patch("mission.subprocess.run") as send:
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp)
                (path / "mission.json").touch()
                with self.assertRaises(FileExistsError):
                    mission.dispatch(path, "gazebo", mission.plan("keep", 3))
            send.assert_not_called()

    def test_mixed_mode_and_stale_pose(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "record"
            shutil.copytree(EX / "keep", path)
            info = dict(mode="gazebo", domain=61, pid=os.getpid(),
                        robots=dict(zip(mission.NAMES.values(), range(81, 85))))
            (path / "session.json").write_text(json.dumps(info))
            (path / "tasks.csv").write_text("t_s,robot,task,status\n")
            source = (path / "states.csv").read_text().splitlines()[:21]
            (path / "states.csv").write_text("\n".join(source) + "\n")
            group = mission.frame(path)
            stamp = float(group["waffle1"]["unix_s"])
            with patch.dict(os.environ, ROS_DOMAIN_ID="61", WAFFLE_NAME="",
                            ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST"):
                names = set(mission.NAMES.values())
                with patch.object(time, "time", return_value=stamp + .1):
                    mission.preflight(path, "gazebo", names, {})
                    with self.assertRaises(ValueError):
                        mission.preflight(path, "nav2", names, {})
                with patch.object(time, "time", return_value=stamp + 5):
                    with self.assertRaises(ValueError):
                        mission.preflight(path, "gazebo", names, {})


if __name__ == "__main__":
    unittest.main()
