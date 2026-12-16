"""이 파일의 사본 work/isaac_pick.py에서 TODO 세 곳을 고치세요."""


def ramp(step, start, duration):
    """start부터 duration 스텝 동안 0에서 1까지 일정하게 늘어납니다."""
    return min(1.0, max(0.0, (step - start) / duration))


def pick(step):
    """0~46. 집을 높이를 기준으로 한 높이(m)와 집게 닫기 여부."""
    # TODO 1. 10~19에 하강하고 21부터 닫습니다. 36~45에 다시 61 mm 올리세요.
    above = 0.061 * (1 - ramp(step, 10, 9))
    closed = False
    return above, closed


def drive(error_x, y, yaw):
    """목표 x - 현재 x, 횡방향 편차(m), 차체 방향(rad)을 받습니다."""
    # TODO 2. x 오차에 비례해 후진하세요. 속도는 ±0.092 m/s 이내로 제한하세요.
    speed = 0.0
    # 후진할 때 y가 양수면 양의 회전으로 보정합니다.
    turn = max(-0.2, min(0.2, -2.0 * yaw + 4.0 * y))
    return speed, turn


def place(step):
    """0~47. 정렬, 하강, 닫힘 여부, 회수 비율을 반환합니다."""
    align = ramp(step, 0, 10)
    lower = ramp(step, 11, 14)
    # TODO 3. 지금은 공중에서 놓칩니다. 하강 완료 두 스텝 뒤에 여세요.
    closed = step < 8
    retreat = ramp(step, 38, 9)
    return align, lower, closed, retreat
