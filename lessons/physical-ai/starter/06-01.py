"""06-01 RobotOps와 운영 계약

발생순 [요청 ID, 성공 여부]에서 ID별 첫 결과만 사용하세요. 성공한 비율을 0~1로 반환하고 요청이 없으면 None입니다.
"""

def solve(events):
    first = {}
    for request, ok in events:
        # TODO 이미 기록한 결과를 덮어쓰지 마세요.
        first[request] = ok
    return sum(first.values()) / len(first) if first else None
