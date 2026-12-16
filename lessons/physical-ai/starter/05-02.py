"""05-02 WebGL과 Three.js 구성

카메라는 −Z를 봅니다. 깊이 0.1~50 m, 가로와 세로 시야각은 각각 90도입니다. |x|와 |y|가 깊이 이하인 점의 ID를 순서대로 반환합니다.
"""

def solve(points):
    visible = []
    for name, x, y, z in points:
        # TODO 깊이의 부호와 가로·세로 범위를 검사하세요.
        depth = abs(z)
        if .1 <= depth <= 50:
            visible.append(name)
    return visible
