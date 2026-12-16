"""05-06 이상 감지와 원격 제어

초기 경고는 꺼짐입니다. 80 이상에서 켜고 70 미만에서 끕니다. 각 입력 직후의 불리언 목록을 반환하세요.
"""

def solve(values):
    states = []
    on = False
    for value in values:
        # TODO 직전 상태를 보존하도록 두 경계에서만 값을 갱신하세요.
        on = value >= 80
        states.append(on)
    return states
