"""23강 Formation과 분리·합류

리더 위치와 상대 위치는 m, 반시계 방향 회전각은 도입니다. 상대 벡터를 원점 기준으로 회전한 뒤 리더 위치를 더합니다. 소수 넷째 자리까지 반환하세요.
"""

import math


def solve(leader, offset, degrees):
    x, y = leader
    u, v = offset
    a = math.radians(degrees)
    # TODO 상대 벡터의 두 성분에 회전 행렬을 적용하세요.
    dx, dy = u, v
    return [round(x + dx, 4), round(y + dy, 4)]
