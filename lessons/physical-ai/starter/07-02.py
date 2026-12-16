"""07-02 Isaac Sim 공장 트윈 설계

물리 주파수와 장치 주파수 목록을 받습니다. 장치 주파수는 물리 주파수의 양의 약수만 허용합니다. 갱신 간격의 최소공배수를 구하고 유효하지 않으면 None을 반환하세요.
"""

def solve(physics, sensors):
    import math
    if not sensors or any(f <= 0 or physics % f for f in sensors):
        return None
    intervals = [physics // f for f in sensors]
    # TODO 가장 느린 주기만 쓰면 놓치는 스텝을 찾아보세요.
    return max(intervals)
