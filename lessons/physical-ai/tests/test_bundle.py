"""Run with python3 -m unittest discover -s tests from lessons/physical-ai."""
import runpy
import tempfile
import unittest
from pathlib import Path

import factory
import lab


class LessonTests(unittest.TestCase):
    def test_starters_are_reproducible(self):
        tasks = lab.read(lab.ROOT / "tasks.json")
        self.assertEqual(len(tasks), 40)
        count = 0
        for code, info in tasks.items():
            with self.subTest(lesson=code):
                script = lab.ROOT / "starter" / (code + ".py")
                cases = lab.read(lab.ROOT / "tests" / "cases" / (code + ".json"))
                self.assertEqual(len(cases), info["counts"])
                solve = runpy.run_path(str(script))["solve"]
                rows = lab.evaluate(solve, cases)
                self.assertTrue(any(not r["passed"] for r in rows))
                for row in rows:
                    self.assertEqual(row["result"], row["initial"])
                count += len(rows)
        self.assertEqual(count, 148)

    def test_industrial_assets(self):
        with tempfile.TemporaryDirectory() as d:
            generated = Path(d) / "candidate.usda"
            for name in factory.SITES:
                for angle in factory.VIEWS:
                    saved = lab.ROOT / "industry" / f"{name}_{angle}.usda"
                    factory.export(name, angle, generated)
                    self.assertEqual(generated.read_text(), saved.read_text())
                    self.assertGreater(saved.with_suffix(".jpg").stat().st_size, 1000)
                    factory.export(name, angle, generated, .38)
                    self.assertNotEqual(generated.read_text(), saved.read_text())

    def test_values(self):
        self.assertTrue(lab.matches([{"x": .1 + .2}], [{"x": .3}]))
        self.assertFalse(lab.matches(True, 1))
        self.assertFalse(lab.matches(None, 0))
        self.assertFalse(lab.matches({"a": 1}, {"b": 1}))

    def test_real_log_sample(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "states.csv"
            path.write_text("t_s,robot,phase,claimant_C\n1,A,WAIT,2\n1,B,GAP,2\n2,A,IDLE,-\n")
            old = lab.ROOT
            try:
                lab.ROOT = Path(d)
                (lab.ROOT / "results").mkdir()
                lab.replay(path, lambda rows: {r[0]: r[1] for r in rows})
                out = (lab.ROOT / "results/19-replay.csv").read_text(encoding="utf-8-sig")
                self.assertEqual(len(out.splitlines()), 3)
                self.assertIn("GAP", out)
            finally:
                lab.ROOT = old


if __name__ == "__main__":
    unittest.main()
