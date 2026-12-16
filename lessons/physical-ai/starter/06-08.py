"""06-08 운영 대시보드와 리포트

완료 건수와 원인별 실패 건수를 받습니다. [최다 원인, 전체 대비 비율, 실패 대비 비율]을 반환하세요. 동률은 이름순입니다. 실패가 없으면 빈 목록입니다.
"""

def solve(done, errors):
    failed = sum(errors.values())
    if not failed:
        return []
    name = min(errors, key=lambda k: (-errors[k], k))
    n = errors[name]
    # TODO 두 비율에 서로 다른 분모를 적용하세요.
    return [name, n/failed, n/failed]
