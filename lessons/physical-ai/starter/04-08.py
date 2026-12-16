"""04-08 공정 평가와 rosbag 재현

시간순으로 정리한 모의 rosbag 추출 행 [작업 ID, 상태, 누적 초]에서 ID별 마지막 행만 사용합니다. DONE 비율과 DONE 평균 초를 반환하세요. 분모가 0인 항목은 None입니다.
"""

def solve(events):
    # TODO 작업 ID를 키로 써서 마지막 행만 남기세요.
    rows = events
    done = [s for _, state, s in rows if state == "DONE"]
    return [len(done)/len(rows) if rows else None, sum(done)/len(done) if done else None]
