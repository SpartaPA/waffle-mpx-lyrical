"""04-03 좌표 변환과 물체 자세

카메라 광학 좌표는 오른쪽 x, 아래 y, 앞 z입니다. 로봇 기준 카메라 위치는 [전방, 왼쪽, 위] m입니다. 광학축이 정면인 경우 로봇 기준 위치 세 성분을 반환하세요.
"""

def solve(point, origin):
    x, y, z = point
    # TODO 축의 순서와 부호를 고치세요.
    axes = [x, y, z]
    return [a + b for a, b in zip(axes, origin)]
