"""06-07 HITL 승인과 감사

요청은 [모델, 설정, 공정]입니다. 승인 공정 이외는 보류, 같은 공정에서 검증된 이전 조합은 복구, 승인 조합은 배포, 나머지는 보류입니다.
"""

def solve(approved, previous, request):
    # TODO 서로 다른 버전을 섞지 말고 승인된 공정만 처리하세요.
    return "배포" if request[0] == approved[0] else "보류"
