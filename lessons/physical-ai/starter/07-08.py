"""07-08 전체 통합과 최종 리포트

행은 [배치와 색, 최종 XY, 목표 XY]입니다. 단위 m를 mm로 바꾸고 유클리드 거리가 가장 큰 [ID, 오차 mm]를 반환하세요. 동률은 먼저 나온 행, 빈 목록은 None입니다.
"""

def solve(records):
    import math
    worst, peak = None, -1
    for name, (x, y), (gx, gy) in records:
        # TODO Y 오차와 단위 변환을 반영하세요.
        error = abs(x - gx)
        if error > peak:
            worst, peak = name, error
    return [worst, round(peak, 3)] if worst is not None else None
