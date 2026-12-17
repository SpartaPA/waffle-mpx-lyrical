"""19강 다중 로봇 시스템의 역할

각 행은 기체명, 상태, 통로 예약자 ID입니다. DRIVE, WAIT, GAP, IDLE을 각각 주행, 대기, 보고 중단, 유휴로 변환하세요. 다른 상태는 미확인입니다. 예약 번호로 기체의 위치를 추정하지 마세요.
"""

# lessons/physical-ai에서 python3 lab.py 19를 실행한 뒤 work/19.py를 수정하세요.
def solve(robots):
    # {}는 빈 딕셔너리입니다. status[기체명]에 해당 기체의 판정 한 개를 기록합니다.
    status = {}
    # 한 행의 세 값을 순서대로 꺼냅니다. phase는 이 기체의 상태이고 owner는 통로 예약자입니다.
    for robot, phase, owner in robots:
        # TODO 예약자가 있는 동안 모든 기체를 주행으로 판단하는 오류를 고치세요.
        status[robot] = "주행" if owner != "-" else "유휴"
    # return을 반복문 밖에 두어 모든 기체의 결과를 한꺼번에 돌려줍니다.
    return status
