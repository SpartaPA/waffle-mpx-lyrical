"""26강 협업 KPI 비교 실험

완료 건수와 전체 경과 초를 사용합니다. 로봇별 대기 합계를 대수로 나눕니다. 두 값 모두 소수 둘째 자리로 반올림하세요. 시간 또는 대수가 0이면 None을 반환합니다.
"""

def solve(done, seconds, wait, count):
    if not seconds or not count:
        return None
    # TODO 초당 처리량과 전체 대기 합계를 요구된 단위로 환산하세요.
    return [round(done / seconds, 2), round(wait, 2)]
