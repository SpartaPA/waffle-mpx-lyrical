"""04-01 요구사항과 성공 조건

행은 [운반 대상 여부, 실제 이동 여부, 소요 초, 오차 mm]입니다. 대상은 이동하고 15초 이내, 오차 5 mm 이하여야 성공합니다. 비대상은 이동하지 않아야 올바른 보류입니다. 두 건수를 순서대로 반환합니다.
"""

def solve(trials):
    moved = held = 0
    for target, action, seconds, error in trials:
        # TODO 대상 여부와 두 허용 한도를 함께 적용하세요.
        if action:
            moved += 1
        else:
            held += 1
    return [moved, held]
