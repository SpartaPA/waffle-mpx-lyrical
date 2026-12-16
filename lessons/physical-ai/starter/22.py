"""22강 V2V 상태 공유 프로토콜

행은 기체, 순번, 지연 ms, 좌표계입니다. map 좌표이며 지연이 0~500 ms이고 같은 기체가 마지막으로 채택한 순번보다 클 때만 [기체, 순번]을 추가하세요.
"""

def solve(packets):
    last, accepted = {}, []
    for robot, seq, delay, frame in packets:
        # TODO 기체마다 마지막으로 채택한 순번을 갱신하세요.
        if delay <= 500:
            accepted.append([robot, seq])
    return accepted
