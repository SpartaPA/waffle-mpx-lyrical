"""19강 다중 로봇 시스템의 역할

각 행은 기체명, 상태, 통로 예약자 ID입니다. DRIVE, WAIT, GAP, IDLE을 각각 주행, 대기, 보고 중단, 유휴로 변환하세요. 다른 상태는 미확인입니다. 예약 번호로 기체의 위치를 추정하지 마세요.
"""

def solve(robots):
    status = {}
    for robot, phase, owner in robots:
        # TODO 예약자가 있는 동안 모든 기체를 주행으로 판단하는 오류를 고치세요.
        status[robot] = "주행" if owner != "-" else "유휴"
    return status
