"""06-03 비용·지연·성공률 평가

각 행은 [지연 ms, 비용 원, 성공 여부]입니다. P95는 정렬 후 ceil(0.95 × N)번째입니다. 총비용을 성공 수로 나누고 분모가 없으면 None을 반환하세요.
"""

def solve(trials):
    import math
    if not trials:
        return [None, None]
    times = sorted(row[0] for row in trials)
    cost = sum(row[1] for row in trials)
    # TODO 순위를 0부터 시작하는 인덱스로 바꾸고 성공 건수로 나누세요.
    rank = len(times) - 1
    n = len(times)
    return [times[rank], cost/n if n else None]
