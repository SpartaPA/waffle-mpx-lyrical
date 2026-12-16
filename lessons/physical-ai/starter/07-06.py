"""07-06 최신 행동 정책 확장

예측한 행동 목록에서 재관측 전 최대 k개만 수행합니다. STOP을 만나면 그 직전까지 실행합니다. [실행할 행동 목록, 경과 ms]를 반환합니다. k는 0 이상입니다.
"""

def solve(actions, k, period_ms):
    executed = []
    # TODO 실행 한도와 중간 정지를 모두 적용하세요.
    for action in actions:
        executed.append(action)
    return [executed, len(executed)*period_ms]
