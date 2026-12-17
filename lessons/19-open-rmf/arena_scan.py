"""CPU ray casting for the Gazebo arena, in the Nav2 map frame."""
# 20강 Gazebo용 모의 라이다입니다. 원본 지도 벽과 다른 기체만 계산하므로 임의로 추가한 Gazebo 소품은 감지하지 않습니다.

import math
import numpy as np
from arena_map import wall_boxes

# -180도부터 179도까지 1도 간격을 라디안으로 바꿉니다. 배열의 180번이 기체 정면입니다.
ANGLES = np.arange(360)*math.pi/180 - math.pi
BOXES = np.asarray(list(wall_boxes()))


def scan_ranges(pose, others):
    # Ray–box intersections for occupied cells, followed by the three moving bodies.
    x, y, yaw = pose
    # 기체 방향 yaw를 더해 지도 기준의 각 광선 방향을 구합니다. NumPy가 360개를 한꺼번에 계산합니다.
    dx = np.cos(ANGLES+yaw)
    dy = np.sin(ANGLES+yaw)
    # 축과 평행한 광선에서 0으로 나누지 않도록 아주 작은 값으로 대체합니다.
    rx = 1 / np.where(np.abs(dx) < 1e-10, 1e-10, dx)
    ry = 1 / np.where(np.abs(dy) < 1e-10, 1e-10, dy)
    # 전치(.T)한 뒤 축을 한 개 늘려 벽마다 모든 광선과의 교차 거리를 계산합니다.
    x0, y0, x1, y1 = BOXES.T[:, :, None]
    ax, bx = (x0-x)*rx, (x1-x)*rx
    ay, by = (y0-y)*ry, (y1-y)*ry
    near = np.maximum(np.minimum(ax,bx), np.minimum(ay,by))
    far = np.minimum(np.maximum(ax,bx), np.maximum(ay,by))
    # 앞에서 만나는 가장 가까운 벽만 남깁니다. np.inf는 교차점이 없다는 뜻입니다.
    hit = np.where((near <= far) & (near > 0), near, np.inf).min(axis=0)
    # 다른 기체의 외곽은 원으로 근사합니다. 같은 광선에서 벽보다 먼저 만난 기체가 있으면 거리를 갱신합니다.
    for u, v, a in others:
        # Circular envelope of a Waffle with its arm stowed, centred on its body.
        px, py = u - .05*math.cos(a) - x, v - .05*math.sin(a) - y
        proj = dx*px + dy*py
        discr = .21**2 - (px*dy-py*dx)**2
        d = proj - np.sqrt(np.maximum(discr,0))
        hit = np.minimum(hit, np.where((discr>=0)&(d>0), d, np.inf))
    # 5 m를 넘는 거리는 무한대로 보내고 ROS 메시지에 넣을 리스트로 바꿉니다.
    return np.where(hit<=5., hit, np.inf).astype(np.float32).tolist()
