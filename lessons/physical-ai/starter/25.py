"""25강 HITL·복구·감사 로그

승인과 요청은 각각 [기체, 버전]입니다. 대상 불일치, 버전 불일치, 만료 순으로 검사하고 모두 통과하면 승인입니다. 정확히 만료 시각에 도착하면 만료입니다.
"""

def solve(ticket, request, now, expires):
    # TODO 두 인자의 각 필드와 만료 조건을 순서대로 확인하세요.
    if now > expires:
        return "만료"
    return "승인"
