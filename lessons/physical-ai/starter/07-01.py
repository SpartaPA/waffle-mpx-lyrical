"""07-01 프로젝트 범위와 기준선

각 시도는 [접근, 접촉, 상승]의 성공 여부입니다. 첫 실패 단계별 건수를 [접근, 접촉, 상승] 순으로 반환하세요.
"""

def solve(runs):
    counts = [0, 0, 0]
    for row in runs:
        for stage, passed in enumerate(row):
            # TODO 한 시도에 원인을 한 번만 기록하세요.
            if not passed:
                counts[stage] += 1
    return counts
