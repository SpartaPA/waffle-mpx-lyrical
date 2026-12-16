"""07-05 GAIL의 원리와 비교

GAIL의 판별기만 분리한 연습입니다. 표본은 [특징 x, 전문가이면 1 아니면 0]입니다. 예측 p와 정답 y로 (p−y)x를 평균해 가중치를 갱신하고 업데이트 후 정확도를 계산하세요.
"""

def solve(samples, weight, lr):
    from math import exp
    def prob(x):
        return 1 / (1 + exp(-weight * x))
    # TODO 교차 엔트로피 손실의 가중치 기울기를 계산하세요.
    gradient = 0.0
    weight -= lr * gradient
    hits = sum((prob(x) >= .5) == bool(y) for x, y in samples)
    return [round(weight, 6), hits / len(samples)]
