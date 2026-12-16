"""07-07 Sim-to-Real 갭 분석

행은 [모의 거리 m, 실물에 해당하는 가상 측정 mm]입니다. 실물−모의 순서로 mm 차이를 반환합니다. 하나라도 없으면 그 위치에 None을 남깁니다.
"""

def solve(pairs):
    out = []
    for sim, real in pairs:
        # TODO 결측을 먼저 확인하고 m를 mm로 바꾸세요.
        out.append(real - sim if real and sim else None)
    return out
