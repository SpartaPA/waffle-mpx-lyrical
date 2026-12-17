"""Common geometry for the lesson 20 Gazebo, RMF and Nav2 arena."""

from pathlib import Path
import math
import yaml

# 월드, 모의 스캔, 경로 검사가 모두 이 지도 파일을 기준으로 합니다. 그림에 표시된 눈금 대신 원본 PGM을 읽습니다.
ARENA = Path(__file__).resolve().parents[1] / '20-task-allocation' / 'arena'
GRAPH20 = ARENA / 'graph.yaml'
MAP = ARENA / 'arena_1216_final.yaml'


# [8:]은 출발점과 목적지 여덟 개를 건너뛰고 순환로 정점만 꺼냅니다.
def is_arena(level):
    return [v[2]['name'] for v in level['vertices'][8:]] == [
        'nw', 'north_in', 'north_out', 'ne_turn', 'ne', 'east',
        'se', 'south_in', 'south_out', 'sw_turn', 'sw', 'west']


def wall_boxes():
    """Merge identical horizontal spans vertically. Return exact map-frame cell edges."""
    from PIL import Image
    params = yaml.safe_load(MAP.read_text())
    # ox, oy는 지도 원점(m), step은 한 칸의 실제 길이(m)입니다. 이 생성기는 회전되지 않은 지도만 지원합니다.
    ox, oy, yaw = params['origin']
    step = params['resolution']
    if yaw or params['negate'] or params['mode'] != 'trinary':
        raise ValueError('Expected the axis-aligned arena_1216_final map')
    with Image.open(MAP.parent / params['image']) as image:
        width, height = image.size
        active = {}
        # 한 줄을 더 순회해 마지막 줄까지 이어진 벽도 닫습니다.
        for j in range(height + 1):
            spans = set()
            start = None
            for col in range(width + 1):
                # 이미지의 행은 위에서 아래로 늘어납니다. height-1-j로 순서를 뒤집어 지도 y축에 맞춥니다.
                solid = (j < height and col < width and
                         1 - image.getpixel((col, height-1-j))/255 > params['occupied_thresh'])
                if solid and start is None:
                    start = col
                if not solid and start is not None:
                    spans.add((start, col))
                    start = None
            # 이전 줄에만 있던 가로 구간을 찾아 직사각형을 완성합니다. yield는 사각형 하나씩 좌표를 돌려줍니다.
            for a, b in sorted(active.keys() - spans):
                bottom = active.pop((a, b))
                yield tuple(round(v, 6) for v in
                            (ox+a*step, oy+bottom*step, ox+b*step, oy+j*step))
            for span in spans:
                active.setdefault(span, j)


# 점에서 각 벽 직사각형까지의 거리를 구해 가장 가까운 벽까지의 거리(m)를 반환합니다.
def clearance(x, y, boxes):
    return min(math.hypot(max(x0-x, 0, x-x1), max(y0-y, 0, y-y1))
               for x0, y0, x1, y1 in boxes)


def validate_arena(level):
    """Check the actual graph, including any surveyed field copy, at <=5 mm intervals."""
    boxes = list(wall_boxes())
    points = [v[:2] for v in level['vertices']]
    # 각 차선을 최대 5 mm 간격으로 나눕니다. 끝점만 검사하면 중간에 있는 벽을 놓칠 수 있습니다.
    for a, b, _ in level['lanes']:
        start, end = points[a], points[b]
        count = max(1, math.ceil(math.dist(start, end) / .005))
        for i in range(count + 1):
            x, y = [p + (q-p)*i/count for p, q in zip(start, end)]
            if not (-.131 < x < 4.269 and -.332 < y < 3.393 and
                    clearance(x, y, boxes) >= .30):
                raise ValueError(f'Arena lane {a}→{b} too close to wall at {x:.3f}, {y:.3f}')
    # 0~7번 정점은 출발점과 목적지입니다. 앞서 비교한 쌍을 빼고 서로의 간격을 검사합니다.
    for i, p in enumerate(points[:8]):
        if any(math.dist(p, q) < .62 for q in points[i+1:8]):
            raise ValueError('Parking positions must be at least 0.62 m apart')


# Nav2가 실제로 보낸 /map을 원본과 대조합니다. 실물에서도 각 기체가 같은 지도를 읽어야 합니다.
def verify_map(msg):
    """Require the Nav2 map to match the supplied geometry before using arena goals."""
    from PIL import Image
    meta = yaml.safe_load(MAP.read_text())
    info = msg.info
    o = info.origin
    if (msg.header.frame_id != 'map' or abs(info.resolution-meta['resolution']) > 1e-6 or
            math.dist([o.position.x, o.position.y], meta['origin'][:2]) > 1e-5 or
            abs(abs(o.orientation.w)-1) > 1e-6):
        return 'Wrong arena map frame, origin or resolution'
    with Image.open(MAP.parent / meta['image']) as im:
        if (info.width, info.height) != im.size:
            return 'Wrong arena map size'
        expected = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
    if len(msg.data) != len(expected):
        return 'Truncated map'
    def occupancy(cell):
        p = 1 - cell / 255
        return 100 if p > meta['occupied_thresh'] else 0 if p < meta['free_thresh'] else -1
    if any(value != occupancy(cell) for cell, value in zip(expected, msg.data)):
        return 'Wall or free space differs from arena_1216_final.pgm'
    return None
