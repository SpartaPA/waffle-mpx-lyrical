"""04-06 Nav2 경로와 장애물 회피

경로는 [이름, 거리 m, 최소 폭 m]입니다. 폭 0.46 m인 로봇에 양쪽으로 각각 margin만큼 필요합니다. 같은 거리면 이름순, 가능한 경로가 없으면 정지입니다. 직선 통로만 다룹니다.
"""

def solve(routes, margin):
    # TODO 로봇 양쪽에 필요한 여유를 반영하세요.
    required = .46
    valid = [(length, name) for name, length, width in routes if width >= required]
    return min(valid)[1] if valid else "정지"
