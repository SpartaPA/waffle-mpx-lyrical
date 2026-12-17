"""CPU ray casting for the Gazebo arena, in the Nav2 map frame."""
import math
import numpy as np
from arena_map import wall_boxes

ANGLES = np.arange(360)*math.pi/180 - math.pi
BOXES = np.asarray(list(wall_boxes()))


def scan_ranges(pose, others):
    # Ray–box intersections for occupied cells, followed by the three moving bodies.
    x, y, yaw = pose
    dx = np.cos(ANGLES+yaw)
    dy = np.sin(ANGLES+yaw)
    rx = 1 / np.where(np.abs(dx) < 1e-10, 1e-10, dx)
    ry = 1 / np.where(np.abs(dy) < 1e-10, 1e-10, dy)
    x0, y0, x1, y1 = BOXES.T[:, :, None]
    ax, bx = (x0-x)*rx, (x1-x)*rx
    ay, by = (y0-y)*ry, (y1-y)*ry
    near = np.maximum(np.minimum(ax,bx), np.minimum(ay,by))
    far = np.minimum(np.maximum(ax,bx), np.maximum(ay,by))
    hit = np.where((near <= far) & (near > 0), near, np.inf).min(axis=0)
    for u, v, a in others:
        # Circular envelope of a Waffle with its arm stowed, centred on its body.
        px, py = u - .05*math.cos(a) - x, v - .05*math.sin(a) - y
        proj = dx*px + dy*py
        discr = .21**2 - (px*dy-py*dx)**2
        d = proj - np.sqrt(np.maximum(discr,0))
        hit = np.minimum(hit, np.where((discr>=0)&(d>0), d, np.inf))
    return np.where(hit<=5., hit, np.inf).astype(np.float32).tolist()
