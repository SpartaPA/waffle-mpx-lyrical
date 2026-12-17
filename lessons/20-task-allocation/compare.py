"""20강 전용. 완료된 두 회차의 작업 ID로 담당자와 구간 명령을 대조합니다."""
# 저장 기록 비교  python3 compare.py example/cross example/auto
# 튜닝 전후 비교  python3 compare.py "$BEFORE" "$AFTER"   (서로 다른 두 LOG 폴더)
# 전후 비교는 같은 요청 방식으로 반복합니다. cross에는 출발점 방문이 들어가고 auto는 목적지만 요청합니다.


import argparse
import csv
import math
from itertools import combinations
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "19-open-rmf" / "runs"
GOALS = [f"goal{i}" for i in range(1, 5)]


def rows(folder, filename, required):
    with (folder / filename).open(encoding="utf-8-sig", newline="") as stream:
        # csv.DictReader는 열 이름으로 값을 찾습니다. yield는 한 행씩 호출자에게 넘깁니다.
        reader = csv.DictReader(stream)
        if not set(required).issubset(reader.fieldnames or ()):
            raise ValueError(f"{folder.name}/{filename}의 열 이름을 확인하세요.")
        yield from reader


def summarize(folder):
    # 같은 작업 ID가 여러 줄에 나타납니다. 마지막 상태만 남겨 상태 전환을 새 작업으로 세지 않습니다.
    events = list(rows(folder, "tasks.csv", ("task", "robot", "status", "t_s")))
    last = {event["task"]: event for event in events}
    done = {key: row for key, row in last.items() if row["status"] == "completed"}
    if len(done) != 4 or len(last) != 4:
        raise ValueError(f"{folder.name} 완료 {len(done)}/{len(last)}. "
                         "한 회차에 작업 네 건만 보내고 4/4 완료 후 비교하세요.")

    # The same waypoint may be sampled many times. Retain changes per task.
    routes = defaultdict(list)
    previous = {}
    wait = 0.0
    # 로봇마다 이전 표본을 따로 기억합니다. WAIT 구간은 이전 표본부터 현재 표본까지의 시간입니다.
    for row in rows(folder, "states.csv", ("task", "robot", "phase", "goal", "t_s")):
        robot, task, goal = row["robot"], row["task"], row["goal"]
        before = previous.get(robot)
        if before and before["phase"] == "WAIT":
            wait += float(row["t_s"]) - float(before["t_s"])
        previous[robot] = row
        if task not in done or row["phase"] != "DRIVE" or not goal:
            continue
        if done[task]["robot"] != robot:
            raise ValueError(f"{folder.name} 담당자가 바뀌었습니다. 작업 {task}의 이력을 확인하세요.")
        # DRIVE 동안 같은 목표가 여러 번 기록됩니다. 연속으로 반복된 이름만 한 번으로 줄입니다.
        if not routes[task] or routes[task][-1] != goal:
            routes[task].append(goal)

    by_goal = {}
    for task, event in done.items():
        route = routes[task]
        targets = [name for name in route if name in GOALS]
        if len(targets) != 1 or route[-1] != targets[0] or targets[0] in by_goal:
            raise ValueError(f"{folder.name} 목표 1~4가 각 한 번씩 기록된 회차가 필요합니다.")
        by_goal[targets[0]] = (event["robot"], route)
    # 경과 시간은 첫 작업 이벤트부터 마지막 완료까지입니다. 첫 이벤트 이전의 입찰 대기는 빠질 수 있습니다.
    # 여러 기체가 동시에 기다리면 WAIT에 각각 더해집니다. 경과 시간과 WAIT를 더하지 마세요.
    elapsed = max(float(r["t_s"]) for r in done.values()) - float(events[0]["t_s"])
    return by_goal, elapsed, wait


def measurements(folder):
    positions, travel = {}, defaultdict(float)
    nearest = math.inf
    stamp = None
    frame = {}
    for row in rows(folder, 'states.csv', ('robot', 't_s', 'x', 'y')):
        if stamp != row['t_s']:
            frame = {}
            stamp = row['t_s']
        name = row['robot']
        point = float(row['x']), float(row['y'])
        # 같은 기체의 연속 위치 사이 거리(m)를 누적합니다. 계획 경로가 아닌 표본 기반의 이동 거리입니다.
        if name in positions:
            travel[name] += math.dist(positions[name], point)
        positions[name] = frame[name] = point
        # 같은 시각에 네 기체가 모였을 때만 여섯 쌍의 중심 간격을 비교합니다. 차체 표면 간격과 구별하세요.
        if len(frame) == 4:
            nearest = min(nearest, *(math.dist(a,b) for a,b in combinations(frame.values(), 2)))
    counts = defaultdict(lambda: [0,0,0])
    if (folder / 'nav2.csv').exists():
        # send는 구간 목표 전송입니다. status=4에 error=0인 결과를 성공으로, status=5를 취소로 셉니다.
        for row in rows(folder, 'nav2.csv', ('domain', 'event', 'status', 'error')):
            counts[row['domain']][0] += row['event'] == 'send'
            counts[row['domain']][1] += row['status'] == '4' and row['error'] == '0'
            counts[row['domain']][2] += row['status'] == '5'
    if len(travel) != 4 or not math.isfinite(nearest):
        raise ValueError(f"{folder.name} 같은 시각의 네 로봇 위치 기록을 확인하세요.")
    return travel, nearest, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", type=Path, help="비교할 두 LOG 폴더. 생략하면 최근 20강 Gazebo 두 회차")
    args = parser.parse_args()
    # 인자가 비면 최근 두 기록을 택합니다. 재시작한 회차가 섞이면 폴더 두 개를 직접 지정하세요.
    folders = args.runs or sorted(p for p in RUNS.glob("*-gazebo") if (p/'nav2.csv').is_file())[-2:]
    if len(folders) != 2 or folders[0].resolve() == folders[1].resolve():
        parser.error("서로 다른 두 회차가 필요합니다. 지정 배정과 자동 배정을 따로 실행하세요.")
    try:
        results = [summarize(folder) for folder in folders]
        details = [measurements(folder) for folder in folders]
        if bool(details[0][2]) != bool(details[1][2]):
            raise ValueError("서로 다른 주행 방식을 비교하고 있습니다. 두 회차 모두 20강 Nav2로 실행하세요.")
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.error(str(error))
    # zip은 폴더·작업·측정 결과를 순서대로 묶고 enumerate(..., 1)은 회차를 1부터 셉니다.
    for i, (folder, (goals, elapsed, wait)) in enumerate(zip(folders, results), 1):
        print(f"\n{i}회차  {folder.name}  ·  완료 4/4")
        for goal in GOALS:
            robot, route = goals[goal]
            print(f"  {goal}  {robot}  {' → '.join(route)}")
        print(f"  첫 작업 이벤트부터 마지막 완료까지 {elapsed:.1f}초  ·  WAIT 합계 {wait:.1f}초")
        travel, nearest, counts = details[i-1]
        print("  주행 거리  " + " · ".join(f"{n} {d:.2f}m" for n,d in sorted(travel.items())))
        print(f"  합계 {sum(travel.values()):.2f}m  ·  중심 간 최소 거리 {nearest:.3f}m")
        for domain, (sent, success, canceled) in sorted(counts.items()):
            print(f"  Nav2 {domain}  전송 {sent}  성공 {success}  취소 {canceled}  기타 {sent-success-canceled}")
    print(f"\ngoal1 담당  {results[0][0]['goal1'][0]} → {results[1][0]['goal1'][0]}")


if __name__ == "__main__":
    main()
