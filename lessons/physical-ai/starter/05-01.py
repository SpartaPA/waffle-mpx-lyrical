"""05-01 디지털 트윈의 범위

입력 행은 [출처, 생성 초, 값]입니다. live 중 현재보다 늦지 않고 생성 후 2초 이내인 최신 값을 반환하세요. 없으면 None입니다.
"""

def solve(signals, now):
    # TODO 과거 기록, 예측, 오래된 값을 제외하세요.
    valid = [(stamp, value) for source, stamp, value in signals]
    return max(valid)[1] if valid else None
