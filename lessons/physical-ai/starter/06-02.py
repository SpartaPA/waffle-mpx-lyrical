"""06-02 로그·메트릭·트레이스

각 구간은 [시작, 종료] ms입니다. 입력 순서에 상관없이 겹치는 구간은 한 번만 세고 비어 있는 시간은 제외하세요.
"""

def solve(spans):
    total = 0
    end = 0
    for a, b in sorted(spans):
        # TODO 아직 세지 않은 부분만 더하고 가장 늦은 종료 시각을 유지하세요.
        total += b - a
        end = b
    return total
