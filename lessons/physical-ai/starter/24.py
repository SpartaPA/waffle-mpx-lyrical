"""24강 교통 예약과 교착 해소

현재 시각이 기존 예약 만료 이상이고 통로가 비었다는 확인과 출구 확보가 모두 있어야 대기열 첫 기체를 반환합니다. 확인되지 않았거나 대기열이 비면 대기입니다.
"""

def solve(now, expires, clear, exit_free, queue):
    # TODO 만료만으로 통로가 비었다고 볼 수 있을까요?
    if queue and now >= expires:
        return queue[0]
    return "대기"
