"""20강. 경기장 일방통행 거리를 구하고 학생이 작성한 solve()로 담당자를 예측합니다."""
import argparse
import heapq
import math
from pathlib import Path
import runpy
import yaml

ROOT = Path(__file__).resolve().parent
GRAPH = ROOT / "arena/graph.yaml"
STUDENT = ROOT.parent / "physical-ai/work/20.py"


def distances(goal):
    level = yaml.safe_load(GRAPH.read_text())["levels"]["L1"]
    points = level["vertices"]
    # 한 목적지까지의 거리를 한 번에 구하기 위해 간선을 거꾸로 탐색합니다.
    incoming = [[] for _ in points]
    for a, b, _ in level["lanes"]:
        incoming[b].append((a, math.dist(points[a][:2], points[b][:2])))
    start = next(i for i, v in enumerate(points) if v[2]["name"] == goal)
    result = [math.inf] * len(points)
    result[start] = 0.
    queue = [(0., start)]
    while queue:
        cost, v = heapq.heappop(queue)
        if cost > result[v]:
            continue
        for u, length in incoming[v]:
            if cost + length < result[u]:
                result[u] = cost + length
                heapq.heappush(queue, (result[u], u))
    return result[:4]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", choices=[f"goal{i}" for i in range(1,5)])
    parser.add_argument("--wait", type=float, nargs=4, default=[0.]*4, help="1~4호기 예상 대기 초")
    parser.add_argument("--speed", type=float, default=.2, help="계산용 직진 속도 m/s")
    args = parser.parse_args()
    if not math.isfinite(args.speed) or args.speed <= 0 or any(
            not math.isfinite(w) or w < 0 for w in args.wait):
        parser.error("양수 속도와 0 이상의 대기 시간을 입력하세요.")
    fleet = []
    for i, (length, wait) in enumerate(zip(distances(args.goal), args.wait), 1):
        drive = length/args.speed
        fleet.append((f"waffle{i}", drive, wait, 1))
        print(f"waffle{i}   {length:.2f} m   이동 {drive:.1f}초   대기 {wait:.1f}초   합계 {drive+wait:.1f}초")
    if STUDENT.is_file():
        print("내 코드가 고른 담당자", runpy.run_path(str(STUDENT))["solve"](.679, fleet))
    else:
        print("담당자 예측은 lessons/physical-ai에서 python3 lab.py 20을 먼저 실행하세요.")


if __name__ == "__main__":
    main()
