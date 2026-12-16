"""05-04 실시간 스트리밍과 신선도

생성·수신·현재 시각은 ms입니다. 잘못된 순서는 시계 오류, 생성 후 500 ms 초과는 지연, 나머지는 최신입니다.
"""

def solve(made, received, now):
    # TODO 생성 시각까지 포함해 경과 시간을 구하세요.
    age = now - received
    return "지연" if age > 500 else "최신"
