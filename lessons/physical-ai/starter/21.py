"""21강 부하 분산과 재배정

행은 기체명, 남은 작업 초, 새 작업 초입니다. 다른 기체에는 인계 시간도 더합니다. 완료 시각이 같으면 기존 담당자 A를 유지하고 이후 이름순으로 고릅니다.
"""

def solve(queue, handoff):
    options = []
    for robot, remaining, job in queue:
        # TODO 기존 담당자와 새 담당자의 완료 시각을 같은 기준으로 비교하세요.
        finish = job
        options.append((finish, robot != "A", robot))
    return min(options)[2]
