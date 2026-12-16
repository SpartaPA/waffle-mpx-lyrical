"""07-04 Behavior Cloning 기준선

정책은 행동 = w × 상태입니다. 학습 쌍 [상태, 전문가 행동]의 평균제곱오차를 w로 미분해 매 스텝 갱신합니다. 학습 후 [w, 평가 MSE]를 반환하세요. 두 세트는 비어 있지 않습니다.
"""

def solve(train, test, lr, steps):
    w = 0.0
    for _ in range(steps):
        # TODO 모든 학습 쌍의 미분값을 평균해 w를 갱신하세요.
        grad = 0.0
        w -= lr * grad
    mse = sum((w*x - y)**2 for x, y in test) / len(test)
    return [round(w, 6), round(mse, 6)]
