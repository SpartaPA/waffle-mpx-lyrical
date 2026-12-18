"""21강 부하 분산과 재배정

행은 기체명, 남은 작업 초, 새 작업 초입니다. 다른 기체에는 인계 시간도 더합니다. 완료 시각이 같으면 기존 담당자 A를 유지하고 이후 이름순으로 고릅니다.
"""

def solve(queue, handoff):
    # queue에서 한 행씩 꺼내 세 변수에 순서대로 대입합니다. 시간 단위는 초입니다.
    options = []
    for robot, remaining, job in queue:
        # TODO 기존 담당자와 새 담당자의 완료 시각을 같은 기준으로 비교하세요.
        finish = job
        # 튜플은 왼쪽 항목부터 비교합니다. 둘째 항목에서는 False가 True보다 앞섭니다.
        options.append((finish, robot != "A", robot))
    # [2]는 선택한 튜플의 세 번째 값, 즉 A~D 중 하나입니다.
    return min(options)[2]
