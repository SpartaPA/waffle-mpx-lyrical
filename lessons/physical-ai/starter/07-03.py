"""07-03 시연 데이터와 에피소드

각 행은 [시연 ID, 배치 ID, 완료 여부]입니다. 미완료는 검수, 지정한 배치는 평가, 나머지는 학습으로 보냅니다. ID를 원래 순서로 모으세요.
"""

def solve(episodes, holdout):
    sets = {"학습": [], "평가": [], "검수": []}
    for episode, layout, finished in episodes:
        # TODO 시연 ID가 아닌 초기 배치 ID를 기준으로 나누세요.
        name = "학습"
        sets[name].append(episode)
    return sets
