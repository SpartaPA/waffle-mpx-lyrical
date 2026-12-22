"""22강 V2V 상태 공유 프로토콜

행은 기체, 순번, 지연 ms, 좌표계입니다. map 좌표이며 지연이 0~500 ms이고 같은 기체가 마지막으로 채택한 순번보다 클 때만 [기체, 순번]을 추가하세요.
"""

def solve(packets):
    # last는 기체 이름을 키로 쓰는 딕셔너리, accepted는 입력 순서를 유지하는 리스트입니다.
    # last.get(robot, 기본값)은 해당 기체를 처음 볼 때 기본값을 반환합니다.
    last, accepted = {}, []
    for robot, seq, delay, frame in packets:
        # 한 행을 네 변수로 나누어 받습니다. delay는 초가 아닌 밀리초입니다.
        # TODO 좌표계, 시간 범위, 직전 순번을 검사하세요. 거절한 행은 last를 바꾸면 안 됩니다.
        # append는 리스트의 마지막에 한 항목을 붙입니다.
        if delay <= 500:
            accepted.append([robot, seq])
    return accepted
