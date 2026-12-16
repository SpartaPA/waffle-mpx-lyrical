"""04-04 Pick-and-Place 상태 기계

미수락은 WAIT, 수락 뒤 접촉이 없으면 RETRY입니다. 접촉 중 상승량 30 mm 미만은 LIFT, 30 mm 이상은 PLACE입니다. 각 시점의 상태를 순서대로 반환하세요.
"""

def solve(samples):
    steps = []
    for accepted, rise_mm, touching in samples:
        # TODO 수락 직후 바로 배치하는 오류를 수정하세요.
        stage = "PLACE" if accepted else "WAIT"
        steps.append(stage)
    return steps
