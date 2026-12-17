"""Check the classroom examples and reject mixed or incomplete sessions."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import summarize

EXAMPLE = Path(__file__).resolve().parent / "example"


class ComparisonTest(unittest.TestCase):
    def test_cross_and_auto(self):
        for run, owners, route, elapsed, wait in (
            ("cross", "1234", ["home1", "west", "east", "goal1"], 122.4, 170.2),
            ("auto", "4321", ["home4", "east", "goal1"], 66.9, 73.2),
        ):
            with self.subTest(run=run):
                goals, duration, total_wait = summarize(EXAMPLE / run)
                for i, owner in enumerate(owners, 1):
                    self.assertEqual(goals[f"goal{i}"][0], f"waffle{owner}")
                self.assertEqual(goals["goal1"][1], route)
                self.assertEqual(round(duration, 1), elapsed)
                self.assertEqual(round(total_wait, 1), wait)

    def test_task_count(self):
        cross = (EXAMPLE / "cross/tasks.csv").read_text().splitlines()
        auto = (EXAMPLE / "auto/tasks.csv").read_text().splitlines()
        with TemporaryDirectory() as tmp:
            for events, count in [(cross[:-1], "3/4"), (cross + auto[1:], "8/8")]:
                with self.subTest(count=count):
                    Path(tmp, "tasks.csv").write_text("\n".join(events))
                    with self.assertRaisesRegex(ValueError, count):
                        summarize(Path(tmp))

    def test_duplicate_destination(self):
        with TemporaryDirectory() as tmp:
            for filename in ("tasks.csv", "states.csv"):
                data = (EXAMPLE / "auto" / filename).read_text()
                Path(tmp, filename).write_text(data.replace(",goal1,", ",goal2,"))
            with self.assertRaisesRegex(ValueError, "목표"):
                summarize(Path(tmp))


if __name__ == "__main__":
    unittest.main()
