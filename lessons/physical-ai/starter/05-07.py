"""05-07 대시보드 통합과 부하 시험

로봇 수, 기체당 보고 Hz, FPS, 프레임당 처리 한도를 받습니다. [프레임당 평균 수신 수, 1초 후 밀린 건수]를 반환하세요. 처리량은 유휴 상태에서 시작하는 균일 유입 모형입니다.
"""

def solve(robots, hz, fps, capacity):
    # TODO 전체 입력률과 전체 처리 가능량을 비교하세요.
    rate = hz
    return [rate/fps, max(0, rate-capacity)]
