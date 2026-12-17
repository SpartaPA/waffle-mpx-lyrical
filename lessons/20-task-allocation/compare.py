"""20강 전용. 완료된 두 회차의 작업 ID로 담당자와 구간 명령을 대조합니다."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "19-open-rmf" / "runs"
GOALS = [f"goal{i}" for i in range(1, 5)]


def rows(folder, filename, required):
    with (folder / filename).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(required).issubset(reader.fieldnames or ()):
            raise ValueError(f"{folder.name}/{filename}의 열 이름을 확인하세요.")
        yield from reader


def summarize(folder):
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
        if not routes[task] or routes[task][-1] != goal:
            routes[task].append(goal)

    by_goal = {}
    for task, event in done.items():
        route = routes[task]
        targets = [name for name in route if name in GOALS]
        if len(targets) != 1 or route[-1] != targets[0] or targets[0] in by_goal:
            raise ValueError(f"{folder.name} 목표 1~4가 각 한 번씩 기록된 회차가 필요합니다.")
        by_goal[targets[0]] = (event["robot"], route)
    elapsed = max(float(r["t_s"]) for r in done.values()) - float(events[0]["t_s"])
    return by_goal, elapsed, wait


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", type=Path, help="비교할 두 LOG 폴더. 생략하면 최근 Gazebo 두 회차")
    args = parser.parse_args()
    folders = args.runs or sorted(p for p in RUNS.glob("*-gazebo") if p.is_dir())[-2:]
    if len(folders) != 2 or folders[0].resolve() == folders[1].resolve():
        parser.error("서로 다른 두 회차가 필요합니다. 지정 배정과 자동 배정을 따로 실행하세요.")
    try:
        results = [summarize(folder) for folder in folders]
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.error(str(error))
    for i, (folder, (goals, elapsed, wait)) in enumerate(zip(folders, results), 1):
        print(f"\n{i}회차  {folder.name}  ·  완료 4/4")
        for goal in GOALS:
            robot, route = goals[goal]
            print(f"  {goal}  {robot}  {' → '.join(route)}")
        print(f"  첫 작업 이벤트부터 마지막 완료까지 {elapsed:.1f}초  ·  WAIT 합계 {wait:.1f}초")
    print(f"\ngoal1 담당  {results[0][0]['goal1'][0]} → {results[1][0]['goal1'][0]}")


if __name__ == "__main__":
    main()
