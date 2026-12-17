"""Common geometry for the lesson 20 Gazebo, RMF and Nav2 arena."""

from pathlib import Path
import math
import yaml

ARENA = Path(__file__).resolve().parents[1] / '20-task-allocation' / 'arena'
GRAPH20 = ARENA / 'graph.yaml'
MAP = ARENA / 'arena_1216_final.yaml'


def is_arena(level):
    return [v[2]['name'] for v in level['vertices'][8:]] == [
        'nw', 'north_in', 'north_out', 'ne_turn', 'ne', 'east',
        'se', 'south_in', 'south_out', 'sw_turn', 'sw', 'west']


def wall_boxes():
    """Merge identical horizontal spans vertically. Return exact map-frame cell edges."""
    from PIL import Image
    params = yaml.safe_load(MAP.read_text())
    ox, oy, yaw = params['origin']
    step = params['resolution']
    if yaw or params['negate'] or params['mode'] != 'trinary':
        raise ValueError('Expected the axis-aligned arena_1216_final map')
    with Image.open(MAP.parent / params['image']) as image:
        width, height = image.size
        active = {}
        for j in range(height + 1):
            spans = set()
            start = None
            for col in range(width + 1):
                solid = (j < height and col < width and
                         1 - image.getpixel((col, height-1-j))/255 > params['occupied_thresh'])
                if solid and start is None:
                    start = col
                if not solid and start is not None:
                    spans.add((start, col))
                    start = None
            for a, b in sorted(active.keys() - spans):
                bottom = active.pop((a, b))
                yield tuple(round(v, 6) for v in
                            (ox+a*step, oy+bottom*step, ox+b*step, oy+j*step))
            for span in spans:
                active.setdefault(span, j)


def clearance(x, y, boxes):
    return min(math.hypot(max(x0-x, 0, x-x1), max(y0-y, 0, y-y1))
               for x0, y0, x1, y1 in boxes)


def validate_arena(level):
    """Check the actual graph, including any surveyed field copy, at <=5 mm intervals."""
    boxes = list(wall_boxes())
    points = [v[:2] for v in level['vertices']]
    for a, b, _ in level['lanes']:
        start, end = points[a], points[b]
        count = max(1, math.ceil(math.dist(start, end) / .005))
        for i in range(count + 1):
            x, y = [p + (q-p)*i/count for p, q in zip(start, end)]
            if not (-.131 < x < 4.269 and -.332 < y < 3.393 and
                    clearance(x, y, boxes) >= .30):
                raise ValueError(f'Arena lane {a}→{b} too close to wall at {x:.3f}, {y:.3f}')
    for i, p in enumerate(points[:8]):
        if any(math.dist(p, q) < .62 for q in points[i+1:8]):
            raise ValueError('Parking positions must be at least 0.62 m apart')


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
