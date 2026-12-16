"""04-02 3D 비전과 카메라 보정

화소 [u,v]와 깊이 mm, 카메라 값 [fx,fy,cx,cy]를 받습니다. X=(u−cx)Z/fx, Y=(v−cy)Z/fy입니다. [X,Y,Z]를 m로 반환하고 깊이가 0 이하면 None을 반환합니다.
"""

def solve(pixel, depth_mm, camera):
    u, v = pixel
    fx, fy, cx, cy = camera
    if depth_mm <= 0:
        return None
    z = depth_mm / 1000
    # TODO 주점을 원점으로 맞추고 거리와 초점거리를 적용하세요.
    return [u, v, z]
