"""Offline regressions for the lesson 20 arena (no ROS or running robots required)."""
import csv
# python3 -m unittest -v test_arena로 실행합니다. 기체에 명령을 보내지 않고 월드와 진입 조건을 검사합니다.
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree as ET

from PIL import Image
import yaml

from arena_cost import distances
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / '19-open-rmf'))
from arena_guard import ArenaGuard, gap
from arena_map import GRAPH20, MAP, clearance, validate_arena, wall_boxes
from arena_scan import scan_ranges
from gazebo_world import build_world


class Body:
    def __init__(self, name, x, y):
        self.name = name
        self.drive = SimpleNamespace(pose=(x, y, 0.))


class ArenaTest(unittest.TestCase):
    # 임시 폴더에서 SDF를 생성해 바퀴 관절과 구동 플러그인 개수를 확인합니다.
    def test_sdf_matches_every_pgm_cell(self):
        params = yaml.safe_load(MAP.read_text())
        ox, oy, _ = params['origin']
        step = params['resolution']
        with tempfile.TemporaryDirectory() as tmp:
            sdf = ET.parse(build_world(Path(tmp), 4, arena20=True))
        self.assertEqual(len(sdf.findall(".//joint[@type='revolute']")), 8)
        self.assertEqual(len(sdf.findall(".//plugin[@filename='gz-sim-diff-drive-system']")), 4)
        # 벽이 차지한 격자를 집합으로 만들고 PGM의 검은 칸과 좌표까지 대조합니다.
        cells = set()
        for shape in sdf.findall(".//model[@name='arena_1216_final']/link/collision"):
            if not shape.get('name').startswith('wall_'):
                continue
            x, y, *_ = map(float, shape.findtext('pose').split())
            w, h, _ = map(float, shape.findtext('geometry/box/size').split())
            for col in range(round((x-w/2-ox)/step), round((x+w/2-ox)/step)):
                for row in range(round((y-h/2-oy)/step), round((y+h/2-oy)/step)):
                    cells.add((col, row))
        with Image.open(MAP.parent/params['image']) as im:
            expected = {(c, im.height-1-r) for r in range(im.height) for c in range(im.width)
                        if im.getpixel((c,r)) == 0}
        self.assertEqual(len(expected), 2012)
        self.assertSetEqual(cells, expected)

    # 일방통행 거리를 확인한 뒤 벽을 가로지르는 연결을 메모리에서만 추가해 검사 실패를 확인합니다.
    def test_one_way_route_and_wall_rejection(self):
        graph = yaml.safe_load(GRAPH20.read_text())['levels']['L1']
        validate_arena(graph)
        d = distances("goal1")
        self.assertEqual([round(v,2) for v in d], [8.79, 5.74, 10.76, 3.77])
        graph['lanes'].append([0, 4, {}])
        with self.assertRaises(ValueError):
            validate_arena(graph)

    # 선행 기체가 있을 때 진입 보류 → 통과 후 진입 허용 → 너무 가까우면 예외 순으로 검사합니다.
    def test_turn_and_merge(self):
        lead = Body("waffle4", .98, .47)
        follow = Body("waffle2", 1.678, .47)
        guard = ArenaGuard([lead, follow])
        self.assertTrue(guard.acquire(lead, (.98, 2.44)))
        self.assertFalse(guard.acquire(follow, (.98, .47)))
        lead.drive.pose = (.98, 1.4, math.pi/2)
        self.assertTrue(guard.acquire(follow, (.98, .47)))
        self.assertEqual(gap((0,1), (0,-1), (1,0), (-1,0)), 0)
        lead.drive.pose = (.98,.47,0.)
        follow.drive.pose = (1.21,.47,0.)
        with self.assertRaises(RuntimeError):
            guard.check()

    # 정면에 기체를 두었을 때 스캔 거리가 짧아지는지와 저장된 예제의 최소 벽 간격을 확인합니다.
    def test_scan_and_recorded_clearance(self):
        hit = scan_ranges((.26,2.44,0.), [])
        self.assertAlmostEqual(hit[0], .391, places=4)
        closer = scan_ranges((.26,2.44,0.), [(1.,2.44,0.)])
        self.assertLess(closer[180], hit[180])
        walls = list(wall_boxes())
        for run in ('cross', 'auto'):
            with (ROOT/'example'/run/'states.csv').open() as f:
                nearest = min(clearance(float(r['x']), float(r['y']), walls)
                              for r in csv.DictReader(f))
                self.assertGreater(nearest, .30)


if __name__ == '__main__':
    unittest.main()
