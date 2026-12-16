"""04-05 SLAM 지도와 Localization

두 표식 사이 거리는 실제 4 m입니다. 격자 수와 m/칸을 곱한 값의 절대 오차가 0.05 m 이하면 지도 합격입니다. 재시작 후 위치 오차는 0.1 m까지 합격입니다. 두 불리언을 반환하세요.
"""

def solve(cells, resolution, drift):
    # TODO 지도 크기와 재시작 오차의 합격 기준을 분리하세요.
    distance = cells
    return [abs(distance - 4) <= .05, True]
