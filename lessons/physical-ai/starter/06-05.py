"""06-05 장애 주입과 복구

시간순 [이벤트, 시각 초]입니다. DOWN 이후 첫 VERIFY_OK까지 걸린 초를 반환하세요. RESTART는 복구 완료가 아닙니다. 검증이 없으면 None입니다.
"""

def solve(events):
    start = None
    for event, stamp in events:
        if event == "DOWN" and start is None:
            start = stamp
        # TODO 처리 검증까지 기다리세요.
        if start is not None and event == "RESTART":
            return stamp - start
    return None
