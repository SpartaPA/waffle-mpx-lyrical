"""06-06 페일오버와 제어권

임대 정보는 [소유자, 세대, 만료 초]입니다. 요청 [송신자, 세대, 수신 초]마다 허용 여부를 반환하세요. 만료와 같은 시각은 거절합니다.
"""

def solve(lease, requests):
    owner, epoch, until = lease
    out = []
    for sender, version, t in requests:
        # TODO 소유자만 맞으면 통과시키는 조건을 보완하세요.
        out.append(sender == owner)
    return out
