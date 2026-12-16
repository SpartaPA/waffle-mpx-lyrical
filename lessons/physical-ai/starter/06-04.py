"""06-04 안정화와 장시간 시험

행은 10분당 [유입 수, 처리 가능 수]입니다. 대기열은 0부터 시작하며 미사용 용량은 소멸합니다. 각 구간 종료 시 대기열 길이를 반환하세요.
"""

def solve(periods):
    backlog = 0
    history = []
    for arrivals, capacity in periods:
        # TODO 이전 구간의 미처리 건수를 반영하세요.
        backlog = arrivals - capacity
        history.append(backlog)
    return history
