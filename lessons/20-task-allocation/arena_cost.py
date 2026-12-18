"""20강. 경기장 일방통행 거리를 구하고 학생이 작성한 solve()로 담당자를 예측합니다."""
# 이 폴더에서 실행합니다. ROS나 Gazebo 없이 경로 길이와 예상 시간을 비교할 수 있습니다.
#   python3 arena_cost.py goal1
#   python3 arena_cost.py goal1 --wait 0 0 0 30
#   python3 arena_cost.py goal1 --speed 0.15
# 한 번에 하나만 바꾸세요. --speed는 이 계산에서만 쓰며 RMF의 limits나 Nav2 속도를 바꾸지 않습니다.

import argparse
import heapq
import math
from pathlib import Path
import runpy
import yaml

# Path의 / 연산은 경로를 잇습니다. 경로는 graph.yaml에서, 선택 함수는 본인의 work/20.py에서 가져옵니다.
ROOT = Path(__file__).resolve().parent
GRAPH = ROOT / "arena/graph.yaml"
STUDENT = ROOT.parent / "physical-ai/work/20.py"


def distances(goal, graph=GRAPH):
    # safe_load로 YAML을 읽고 딕셔너리의 두 키를 차례로 찾아 1층 그래프를 꺼냅니다.
    level = yaml.safe_load(graph.read_text())["levels"]["L1"]
    points = level["vertices"]
    # 한 목적지까지의 거리를 한 번에 구하기 위해 간선을 거꾸로 탐색합니다.
    # 정점마다 독립된 빈 리스트를 만듭니다. [[]] * len(points)는 모든 칸이 같은 리스트를 가리키므로 피합니다.
    incoming = [[] for _ in points]
    # lanes의 행은 [출발 번호, 도착 번호, 속성]입니다. _는 여기서 쓰지 않는 속성을 받습니다.
    # [:2]로 x, y만 꺼냅니다. 각 간선의 길이를 더하므로 벽 너머 목적지까지의 직선거리와 다릅니다.
    for a, b, _ in level["lanes"]:
        incoming[b].append((a, math.dist(points[a][:2], points[b][:2])))
    # enumerate로 번호와 정점을 함께 읽고 next로 이름이 맞는 정점 하나를 찾습니다.
    start = next(i for i, v in enumerate(points) if v[2]["name"] == goal)
    # 다익스트라 알고리즘입니다. 목표에서 자기 자신까지는 0 m, 아직 도달하지 못한 정점까지는 무한대입니다.
    result = [math.inf] * len(points)
    result[start] = 0.
    queue = [(0., start)]
    # heapq는 거리가 가장 짧은 후보를 먼저 꺼냅니다. 여기서 cost는 누적 거리(m)입니다.
    while queue:
        cost, v = heapq.heappop(queue)
        # 더 짧은 경로를 이미 찾았으면 오래된 후보를 건너뜁니다.
        if cost > result[v]:
            continue
        for u, length in incoming[v]:
            # 현재 정점을 거쳐 목표로 가는 편이 짧을 때만 기록을 갱신합니다. 역탐색해도 주행 방향은 그대로입니다.
            if cost + length < result[u]:
                result[u] = cost + length
                heapq.heappush(queue, (result[u], u))
    # 그래프의 0~3번 정점이 home1~home4입니다. 반환 순서와 --wait의 호기 순서를 맞추세요.
    return result[:4]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", choices=[f"goal{i}" for i in range(1,5)])
    # nargs=4는 네 값을 모두 받습니다. 예를 들어 --wait 0 7 0 0은 2호기에만 7초를 더합니다.
    parser.add_argument("--wait", type=float, nargs=4, default=[0.]*4, help="1~4호기 예상 대기 초")
    parser.add_argument("--speed", type=float, default=.2, help="계산용 직진 속도 m/s")
    args = parser.parse_args()
    # 0으로 나누거나 음수 대기, NaN, 무한대를 넣지 못하도록 검사합니다.
    if not math.isfinite(args.speed) or args.speed <= 0 or any(
            not math.isfinite(w) or w < 0 for w in args.wait):
        parser.error("양수 속도와 0 이상의 대기 시간을 입력하세요.")
    fleet = []
    # zip은 같은 순서의 거리와 대기를 짝짓고 enumerate(..., 1)은 호기 번호를 1부터 붙입니다.
    for i, (length, wait) in enumerate(zip(distances(args.goal), args.wait), 1):
        # 이동 초 = 거리(m) ÷ 속도(m/s). 예를 들어 1.2 m를 0.2 m/s로 가면 6초입니다.
        # 대기 3초를 더하면 9초입니다. 가속·회전·다른 작업은 이 단순 예측에 포함하지 않습니다.
        # 추가 실험에서 대기 1초에 2점을 주면 6 + 2 × 3 = 12점입니다. 이 점수를 실제 소요 시간(초)과 구별하세요.
        drive = length/args.speed
        # 마지막 1은 가상의 적재 한도(kg)입니다. :.2f와 :.1f는 화면에 표시할 때만 반올림합니다.
        fleet.append((f"waffle{i}", drive, wait, 1))
        print(f"waffle{i}   {length:.2f} m   이동 {drive:.1f}초   대기 {wait:.1f}초   합계 {drive+wait:.1f}초")
    # 가중치 실험은 기본 시험 통과 후 work/20.py에서 대기 항의 계수만 1 → 2로 바꿔 진행합니다.
    # python3 arena_cost.py goal1 --wait 0 0 0 6을 변경 전후에 실행한 다음 계수를 1로 되돌리세요.
    # 표의 합계는 항상 이동 초 + 대기 초입니다. 아래 선택 결과는 work/20.py의 구현에 따라 달라집니다.
    # run_path로 불러온 solve에 가상 화물 0.679 kg과 후보 목록을 전달합니다. 실제 입찰과는 독립적입니다.
    if STUDENT.is_file():
        print("내 코드가 고른 담당자", runpy.run_path(str(STUDENT))["solve"](.679, fleet))
    else:
        print("담당자 예측은 lessons/physical-ai에서 python3 lab.py 20을 먼저 실행하세요.")


# 이 파일을 직접 실행할 때만 main을 호출합니다. 테스트에서 distances만 가져오면 실행되지 않습니다.
if __name__ == "__main__":
    main()
