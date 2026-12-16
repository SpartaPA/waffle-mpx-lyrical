"""20강 Task Allocation과 비용 함수

후보 행은 기체명, 이동 초, 대기 초, 가상 적재 한도 kg입니다. 한도를 넘으면 제외합니다. 총시간이 같으면 이름순으로 결정하고 후보가 없으면 보류를 반환하세요.
"""

def solve(kg, fleet):
    scores = []
    for name, drive, wait, limit in fleet:
        # TODO 한도 검사와 대기 시간을 반영하세요.
        scores.append((drive, name))
    return min(scores)[1] if scores else "보류"
