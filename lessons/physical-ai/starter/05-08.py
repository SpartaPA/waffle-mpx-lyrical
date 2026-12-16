"""05-08 운영 화면 검증과 인계

각 행은 [올바른 조치 여부, 판단 초]입니다. 전체 정답 비율과 정답자 시간의 중앙값을 반환합니다. 해당 자료가 없으면 None입니다.
"""

def solve(actions):
    from statistics import median
    # TODO 시간 지표의 대상만 올바르게 걸러내세요.
    times = [t for ok, t in actions]
    return [len(times)/len(actions) if actions else None, median(times) if times else None]
