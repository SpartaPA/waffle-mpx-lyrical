"""05-05 배터리·부하·작업효율

일한 분, 전체 분, 완료 수, 배터리 %로 [가동률, 시간당 완료 수, 배터리]를 반환합니다. 미수신은 None으로 유지합니다. 전체 시간 0은 두 비율 모두 None입니다.
"""

def solve(busy, minutes, done, battery):
    if not minutes:
        return [None, None, battery]
    # TODO 분모와 시간 단위를 확인하고 미수신을 보존하세요.
    return [busy / minutes, done, battery or 0]
