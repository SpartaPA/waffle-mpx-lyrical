"""04-07 비전·주행·조작 통합

관측 행은 [물체명, 좌표계, 관측 초]입니다. 도착 이후부터 현재까지 map에서 얻은 나이 0.3초 이하의 A만 허용하고 해당 시각 목록을 반환하세요.
"""

def solve(seen, arrived, now):
    times = []
    for name, frame, stamp in seen:
        # TODO 도착 전, 다른 좌표계, 미래, 만료된 관측을 거르세요.
        if name == "A":
            times.append(stamp)
    return times
