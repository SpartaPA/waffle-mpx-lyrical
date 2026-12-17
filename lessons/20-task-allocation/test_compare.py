"""Check the classroom examples and reject mixed or incomplete sessions."""

# python3 -m unittest -v test_compare로 저장 기록의 계산 결과를 검사합니다.
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import measurements, summarize

EXAMPLE = Path(__file__).resolve().parent / "example"


class ComparisonTest(unittest.TestCase):
    # 같은 함수를 두 예제에 적용합니다. 아래 기대값은 저장된 회차 기준이므로 새 주행마다 일치할 필요는 없습니다.
    def test_cross_and_auto(self):
        for run, owners, route, elapsed, wait in (
            ("cross", "1234", ["nw", "north_in", "north_out", "ne_turn", "ne", "se",
                                "south_in", "south_out", "goal1"], 75.6, 21.2),
            ("auto", "4121", ["se", "south_in", "south_out", "goal1"], 49.0, 3.4),
        ):
            with self.subTest(run=run):
                goals, duration, total_wait = summarize(EXAMPLE / run)
                for i, owner in enumerate(owners, 1):
                    self.assertEqual(goals[f"goal{i}"][0], f"waffle{owner}")
                self.assertEqual(goals["goal1"][1], route)
                self.assertEqual(round(duration, 1), elapsed)
                self.assertEqual(round(total_wait, 1), wait)

    # 거리 합계, 최소 간격, 구간 요청 수와 성공·취소 수를 확인합니다.
    def test_nav2_results(self):
        for mode, length, requests in [('cross', 34.07, 36), ('auto', 12.11, 14)]:
            travel, nearest, counts = measurements(EXAMPLE / mode)
            self.assertEqual(round(sum(travel.values()), 2), length)
            self.assertGreater(nearest, 0.9)
            self.assertEqual(sum(x[0] for x in counts.values()), requests)
            self.assertTrue(all(sent == ok and not cancel for sent, ok, cancel in counts.values()))

    # 임시 폴더에서만 일부 작업을 빼거나 두 회차를 합칩니다. assertRaisesRegex는 예상 오류와 문구를 검사합니다.
    def test_task_count(self):
        cross = (EXAMPLE / "cross/tasks.csv").read_text().splitlines()
        auto = (EXAMPLE / "auto/tasks.csv").read_text().splitlines()
        with TemporaryDirectory() as tmp:
            for events, count in [(cross[:-1], "3/4"), (cross + auto[1:], "8/8")]:
                with self.subTest(count=count):
                    Path(tmp, "tasks.csv").write_text("\n".join(events))
                    with self.assertRaisesRegex(ValueError, count):
                        summarize(Path(tmp))

    # 완료가 네 건이어도 같은 목적지가 두 번이면 비교용 기록에서 제외합니다.
    def test_duplicate_destination(self):
        with TemporaryDirectory() as tmp:
            for filename in ("tasks.csv", "states.csv"):
                data = (EXAMPLE / "auto" / filename).read_text()
                Path(tmp, filename).write_text(data.replace(",goal1,", ",goal2,"))
            with self.assertRaisesRegex(ValueError, "목표"):
                summarize(Path(tmp))


if __name__ == "__main__":
    unittest.main()
