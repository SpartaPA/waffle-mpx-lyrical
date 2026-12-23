"""23강. 편대의 합류 지점을 계산하고 Gazebo에서 관찰합니다. 실물 연결은 지원하지 않습니다."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys
import time
import urllib.request

import yaml

HERE = Path(__file__).resolve().parent
LAB = HERE.parent / "physical-ai"
sys.path.insert(0, str(HERE.parent / "22-v2v"))
import session
from session import mission
from arena_map import GRAPH20

# 1호기의 합류 목표가 기준점입니다. 편대의 기준 방향은 지도 +x에서 반시계 90도입니다.
# 지도에서 재어 둔 각 자리의 (앞, 왼쪽) 거리입니다. 단위는 m입니다.
OFFSETS = {"waffle1": (0, 0), "waffle2": (-.440, -.780),
           "waffle3": (1.219, -.002), "waffle4": (.779, -.782)}
TOL = .08
NAMES = list(OFFSETS)


@lru_cache(maxsize=16)
def places(graph):
    vertices = yaml.safe_load(graph.read_text())["levels"]["L1"]["vertices"]
    return {v[2]["name"]: v[:2] for v in vertices[:8]}


def student(starter=False):
    # 웹으로는 코드를 받지 않습니다. 수강생이 이 PC에서 작성한 파일만 엽니다.
    file = LAB / ("starter" if starter else "work") / "23.py"
    if not file.exists():
        raise ValueError("먼저 lessons/physical-ai에서 python3 lab.py 23을 실행하세요.")
    solve = runpy.run_path(str(file))["solve"]
    cases = json.loads((LAB / "tests/cases/23.json").read_text())
    score = sum(solve(**c["inputs"]) == c["expected"] for c in cases)
    return solve, score


def calculate(solve, graph=GRAPH20, degrees=90):
    # 연습용 각도는 자유롭게 바꿔도 됩니다. drive는 등록된 90도 배치만 허용합니다.
    pts = places(graph)
    goals = [k for k in pts if k.startswith("goal")]
    result = {}
    for name, offset in OFFSETS.items():
        xy = solve(list(pts["goal1"]), list(offset), degrees)
        if not (isinstance(xy, list) and len(xy) == 2
                and all(type(v) in (float, int) and math.isfinite(v) for v in xy)):
            raise ValueError("solve의 반환값은 유한한 수 두 개가 든 리스트여야 합니다.")
        key = min(goals, key=lambda g: math.dist(xy, pts[g]))
        diff = math.dist(xy, pts[key])
        result[name] = dict(xy=xy, slot=key, error=diff, match=diff <= .01)
    return result


def valid(result, score):
    # 다른 각도나 벽 안의 좌표를 임의의 Nav2 목표로 전송하지 않습니다.
    allowed = ["goal1", "goal3", "goal2", "goal4"]
    return (score == 4 and list(result) == NAMES and
            all(v["match"] and v["slot"] == g for v, g in zip(result.values(), allowed)))


def schedule(folder, seconds):
    solve, score = student()
    targets = calculate(solve, folder / "graph.yaml")
    if not valid(targets, score):
        raise ValueError("기본 4/4와 90도 목표 네 곳의 일치 여부를 확인하세요. 전송하지 않았습니다.")
    # 21강의 시작 위치·자세, 단일 회차, 작업 ID 검사를 그대로 사용합니다.
    jobs = [dict(robot=n, target=t["slot"], order="F"+n[-1], release=wait)
            for (n, t), wait in zip(targets.items(), [6, 9+seconds, 0, 0])]
    return dict(policy="formation23", rotation=90, targets=targets, extra=seconds, jobs=jobs)


def batch(folder):
    file = folder / "mission.json"
    if not file.is_file():
        return {}
    data = json.loads(file.read_text())
    if data.get("policy") != "formation23":
        raise ValueError("다른 강의의 주행 기록입니다. 기존 A를 종료하고 23강에서 시작하세요.")
    return data


def accepted(folder, home):
    # RMF의 접수 ID로 출발과 복귀를 분리합니다. 쓰는 도중의 마지막 줄은 다음에 읽습니다.
    path = folder / ("return23.jsonl" if home else "sent.jsonl")
    if not path.exists():
        return {}
    return {r["robot"]: r["task"] for line in path.read_text().splitlines(keepends=True)
            if line.endswith("\n") for r in [json.loads(line)]}


def judge(group, targets, ids, complete, limit=TOL, now=None):
    rows = {}
    for name, target in targets.items():
        r = group[name]
        xy = [float(r["x"]), float(r["y"])]
        # 제곱 차의 합에 제곱근을 취한 평면 거리입니다. 표시용 반올림 전에 판정합니다.
        error = math.dist(xy, target)
        fresh = 0 <= float(r["age_s"]) <= 2
        if now is not None:
            fresh = fresh and 0 <= now - float(r["unix_s"]) <= 2
        done = (name, ids.get(name)) in complete
        idle = r["phase"] == "IDLE" and not r["task"]
        ready = done and idle and fresh and error <= limit
        rows[name] = dict(xy=xy, goal=target, error=error, done=done, fresh=fresh,
                          phase=r["phase"], ready=ready, requested=name in ids)
    return rows


def snapshot(folder, limit=TOL, live=True, home=None):
    info = batch(folder)
    pts = places(folder / "graph.yaml")
    if home is None:
        home = (folder / "return23.jsonl").exists()
    goals = {n: pts["home"+n[-1] if home else "goal"+k] for n, k in zip(NAMES, "1324")}
    tasks = mission.rows(folder / "tasks.csv")
    complete = {(r["robot"], r["task"]) for r in tasks if r["status"] == "completed"}
    group = mission.frame(folder)
    ids = accepted(folder, home)
    rows = judge(group, goals, ids, complete, limit, time.time() if live else None)
    count = sum(x["ready"] for x in rows.values())
    if home:
        stage = "복귀 완료" if count == 4 else "복귀 중"
    elif not info:
        stage = "출발 전"
    elif count == 4:
        stage = "합류 완료"
    else:
        # 2 cm로 재판정해 전부 보류되어도 이미 멈춘 기체를 주행 중으로 표시하지 않습니다.
        stage = "합류 대기" if any(r["done"] for r in rows.values()) else "분리 주행"
    return dict(run=folder.name, stage=stage, count=count, rows=rows, home=home, limit=limit,
                extra=info.get("extra", 0), time=float(group[NAMES[0]]["t_s"]))


def timeline(folder):
    # 합류 작업 네 건의 ID만 뽑습니다. 홈 복귀 기록과 섞이지 않습니다.
    ids = accepted(folder, False)
    events = [r for r in mission.rows(folder / "tasks.csv")
              if ids.get(r["robot"]) == r["task"]]
    starts = [float(r["t_s"]) for r in events if r["status"] == "underway"]
    if not starts:
        raise ValueError("첫 작업의 underway 기록을 기다리세요.")
    first = min(starts)
    finish = {r["robot"]: float(r["t_s"])-first for r in events if r["status"] == "completed"}
    return sorted(finish.items(), key=lambda item: (item[1], item[0]))


def report(data):
    print(data["run"], data["stage"], f'{data["count"]}/4', f'허용 오차 {data["limit"]*100:g} cm')
    for name, row in data["rows"].items():
        print(name, row["phase"], "작업 완료" if row["done"] else "미완료",
              f'오차 {row["error"]*100:.2f} cm', "도착" if row["ready"] else "보류")


def send(folder, home, seconds):
    # A의 실제 회차와 B가 바라보는 회차를 대조합니다.
    with urllib.request.urlopen("http://127.0.0.1:3023/state", timeout=2) as stream:
        seen = json.load(stream)
    if seen.get("run") != folder.name:
        raise ValueError("B에서 같은 회차의 상태판을 시작하세요.")
    if not home:
        if batch(folder):
            raise ValueError("회차당 주행은 한 번입니다. 새 주행은 A부터 다시 시작하세요.")
        mission.dispatch(folder, "gazebo", schedule(folder, seconds))
        print("23강 합류 판정은 상태판과 bash run.bash report 명령에서 확인하세요.")
        return
    if not batch(folder) or (folder / "return23.jsonl").exists():
        raise ValueError("23강 주행을 마친 뒤 한 번만 복귀할 수 있습니다.")
    data = snapshot(folder)
    if data["count"] != 4:
        raise ValueError("합류 완료 4/4와 IDLE을 확인하세요.")
    # 복귀 직전 판정에 쓰인 네 위치와 작업 상태를 보존합니다.
    with (folder / "return23.jsonl").open("x", buffering=1) as log:
        (folder / "joined23.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
        for name in NAMES:
            if session.current() != folder:
                raise ValueError("실행 회차가 변경되었습니다.")
            state = snapshot(folder, home=False)
            if not state["rows"][name]["ready"] or not all(r["fresh"] for r in state["rows"].values()):
                raise ValueError("복귀 대기 기체 또는 위치 수신 상태를 확인하세요.")
            dest = "home"+name[-1]
            args = [sys.executable, str(mission.RMF / "task.py"), "patrol", dest, "--robot", name]
            proc = subprocess.run(args, capture_output=True, text=True, timeout=24)
            fields = proc.stdout.split()
            if proc.returncode or len(fields) != 4 or fields[:2] != ["robot_task_request", name]:
                raise ValueError(f"{name} 복귀 접수 확인 실패. 추가 요청 전에 A에서 상태를 확인하세요.")
            print(json.dumps(dict(robot=name, target=dest, task=fields[2])), file=log)
            print(name, dest, "복귀 접수", fields[2])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("check")
    plan = sub.add_parser("plan")
    plan.add_argument("--starter", action="store_true")
    plan.add_argument("--angle", type=int, choices=range(-180, 181, 30), default=90)
    drive = sub.add_parser("drive")
    drive.add_argument("--delay", type=int, choices=range(0, 61), default=0, metavar="0~60")
    sub.add_parser("home")
    sub.add_parser("web")
    show = sub.add_parser("report")
    show.add_argument("--cm", type=int, choices=range(1, 16), default=8, metavar="1~15")
    show.add_argument("--run", type=Path, help="종료된 회차의 LOG 폴더")
    show.add_argument("--timeline", action="store_true", help="합류 작업의 완료 순서와 시간")
    show.add_argument("--joined", action="store_true", help="복귀 직전에 저장된 합류 기록")
    args = p.parse_args()
    if args.mode == "check":
        if session.active():
            raise ValueError("이미 경기장을 실행 중입니다. 기존 A에서 회차를 확인하세요.")
        return
    if args.mode == "plan":
        solve, score = student(args.starter)
        layout = calculate(solve, degrees=args.angle)
        print(f'기본 시험 {score}/4   편대 {args.angle}°   계산만 수행합니다.')
        for name, item in layout.items():
            print(name, item["xy"], "일치" if item["match"] else "범위 밖", item["slot"],
                  f'거리 {item["error"]*100:.2f} cm')
        print("주행 조건 충족" if args.angle == 90 and valid(layout, score) else "주행 보류")
        return
    if args.mode == "report":
        folder = args.run or session.current()
        if not batch(folder):
            raise ValueError("23강 주행 기록이 없습니다.")
        if args.timeline:
            times = timeline(folder)
            print("합류 작업 완료 순서 (첫 underway 기준)")
            for name, seconds in times:
                print(f"{name}  +{seconds:.2f}초")
            if len(times) == 4:
                print(f"첫 완료와 마지막 완료 차이 {times[-1][1]-times[0][1]:.2f}초")
            return
        if args.joined:
            if not (folder / "joined23.json").exists():
                raise ValueError("home 직전에 합류 위치가 저장됩니다. 복귀 전에는 --joined 없이 조회하세요.")
            data = json.loads((folder / "joined23.json").read_text())
            data["limit"] = args.cm/100
            for row in data["rows"].values():
                row["ready"] = row["error"] <= data["limit"]
            data["count"] = sum(x["ready"] for x in data["rows"].values())
            data["stage"] = "합류 완료" if data["count"] == 4 else "합류 대기"
        else:
            data = snapshot(folder, args.cm/100, live=args.run is None)
        report(data)
        return
    folder = session.current()
    if args.mode == "web":
        import dashboard
        dashboard.serve(folder)
    else:
        send(folder, args.mode == "home", getattr(args, "delay", 0))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, SyntaxError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(f"중단  {exc}\n이미 접수된 요청은 계속될 수 있습니다. A와 B를 먼저 확인하세요.") from exc
