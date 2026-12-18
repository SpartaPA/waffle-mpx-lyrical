"""J17을 배정하고 네 대에 서로 다른 목적지를 한 번씩 요청합니다. 기본은 계획만 출력합니다."""

import argparse
import csv
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

import yaml

LESSONS = Path(__file__).resolve().parents[1]
RMF = LESSONS / "19-open-rmf"
ARENA = LESSONS / "20-task-allocation"
LAB = LESSONS / "physical-ai"
WORK = LAB / "work/21.py"
GRAPH = ARENA / "arena/graph.yaml"
sys.path.insert(0, str(ARENA))
import arena_cost

# 딕셔너리로 21강의 A~D를 실제 등록 이름과 연결합니다. A는 J17의 원래 담당자입니다.
NAMES = dict(zip("ABCD", ("waffle1", "waffle2", "waffle3", "waffle4")))
# J17~J20은 수업용 주문 번호입니다. RMF가 발급하는 작업 ID는 전송 후 따로 보관합니다.
ORIGINAL = {"A": 1, "B": 3, "C": 2, "D": 4}
BACKLOG = [6, 9, 0, 0]  # 네 대가 각자 앞선 작업을 마치기까지 걸린다고 가정한 초
SPEED = 0.185  # 일방통행 거리로 시간을 추정할 때만 사용합니다. Nav2의 속도 명령은 바뀌지 않습니다.


def student_choice(queue, handoff):
    # solve()를 고쳐야 실습 결과가 주행 계획에 반영됩니다. 기본 시험도 같은 함수로 검사합니다.
    if not WORK.is_file():
        raise ValueError("먼저 ../physical-ai에서 python3 lab.py 21을 실행하고 work/21.py를 수정하세요.")
    solve = runpy.run_path(str(WORK))["solve"]
    cases = json.loads((LAB / "tests/cases/21.json").read_text())
    for case in cases:
        if solve(**case["inputs"]) != case["expected"]:
            raise ValueError("기본 시험 미통과. ../physical-ai에서 python3 lab.py 21로 확인하세요.")
    # 목록 사본을 건네 함수가 정렬하더라도 아래에서 원래 순서를 유지합니다.
    owner = solve(list(queue), handoff)
    if owner not in NAMES:
        raise ValueError("solve가 A, B, C, D 중 한 이름을 반환해야 합니다.")
    return owner


def plan(policy, handoff, graph=GRAPH, choose=student_choice):
    # 20강과 같은 거리 계산기를 씁니다. 실물은 해당 회차에 실제로 읽어들인 현장 그래프를 사용합니다.
    durations = {g: [round(d / SPEED, 1) for d in arena_cost.distances(f"goal{g}", graph)]
                 for g in range(1, 5)}
    if any(not math.isfinite(t) for times in durations.values() for t in times):
        raise ValueError("도달할 수 없는 목적지가 있습니다.")
    # enumerate는 인덱스를 0부터 붙입니다. 각 행은 (기체, 남은 시간, G1까지의 예상 이동 초)입니다.
    queue = [(k, BACKLOG[i], durations[1][i]) for i, k in enumerate(NAMES)]
    owner = "A" if policy == "keep" else choose(queue, handoff)
    assigned = ORIGINAL.copy()
    # 아직 ROS로 보내지 않은 두 작업의 담당자만 교환합니다. 진행 중인 로봇을 취소하지 않습니다.
    assigned["A"], assigned[owner] = assigned[owner], assigned["A"]
    jobs = []
    for i, key in enumerate(NAMES):
        goal = assigned[key]
        # 새 담당자가 J17을 인계받는 경우에만 인계 시간을 한 번 부과합니다.
        delay = BACKLOG[i] + (handoff if key == owner and key != "A" else 0)
        jobs.append(dict(order=f"J{16+goal}", robot=NAMES[key], target=f"goal{goal}",
                         release=delay, predicted=round(delay + durations[goal][i], 1)))
    return dict(policy=policy, handoff=handoff, backlog=BACKLOG, speed=SPEED,
                queue=queue, owner=NAMES[owner], jobs=jobs)


def show(batch):
    print("G1 후보   남은 초   이동 초")
    for key, left, travel in batch["queue"]:
        print(f"{key} {NAMES[key]}  {left:4}  {travel:7.1f}")
    print(f"인계 {batch['handoff']}초   J17  waffle1 → {batch['owner']}")
    for j in batch["jobs"]:
        print(f"{j['order']}  {j['robot']}  {j['target']}  요청 예정 +{j['release']}초"
              f"  예상 완료 +{j['predicted']:.1f}초")
    ends = [j["predicted"] for j in batch["jobs"]]
    print(f"마지막 예상 완료 {max(ends):.1f}초   편차 {max(ends)-min(ends):.1f}초")


def rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def frame(folder):
    # 파일 끝의 쓰는 중인 줄은 무시합니다. 같은 시각의 완전한 네 행을 한 세트로 읽습니다.
    with (folder / "states.csv").open("rb") as f:
        header = f.readline()
        f.seek(max(f.tell(), os.fstat(f.fileno()).st_size - 16384))
        lines = f.readlines()[:-1]
    frames = {}
    for row in csv.DictReader([header.decode()] + [line.decode() for line in lines[1:]]):
        frames.setdefault(row["t_s"], {})[row["robot"]] = row
    for group in reversed(frames.values()):
        if set(group) == set(NAMES.values()):
            return group
    raise ValueError("네 대의 상태를 기다리세요.")


def preflight(folder, mode, pending, submitted):
    # 터미널 A에서 확인한 LOG 경로를 사용합니다. 폴더 이름만 보고 실물과 모의를 추정하지 않습니다.
    meta = json.loads((folder / "session.json").read_text())
    domain = int(os.environ.get("ROS_DOMAIN_ID", "-1"))
    base = 80 if mode == "gazebo" else 50
    expected = {name: base + i for i, name in enumerate(NAMES.values(), 1)}
    if (meta["mode"] != mode or meta["domain"] != domain or meta["robots"] != expected
            or domain < 0 or os.environ.get("WAFFLE_NAME")):
        raise ValueError("현재 회차와 관제 터미널의 모드, 도메인 또는 기체 이름이 다릅니다.")
    if mode == "gazebo" and (domain in [29, 51, 52, 53, 54, 81, 82, 83, 84]
                             or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST"):
        raise ValueError("가상 실습은 LOCALHOST와 별도 관제 도메인(예시 61)을 사용하세요.")
    if mode == "nav2" and (os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST"
                           or domain != 29):
        raise ValueError("실물 관제 환경을 다시 불러오세요. 도메인 29와 팀 네트워크가 필요합니다.")
    os.kill(meta["pid"], 0)  # 신호 0은 이 PC에서 어댑터 프로세스의 존재만 확인합니다.
    group = frame(folder)
    homes = yaml.safe_load((folder / "graph.yaml").read_text())["levels"]["L1"]["vertices"]
    for i, name in enumerate(NAMES.values()):
        row = group[name]
        age = time.time() - float(row["unix_s"])
        if not (0 <= age < 2 and -.5 <= float(row["age_s"]) <= 2) or row["phase"] in ("GAP", "CANCEL"):
            raise ValueError(f"{name} 위치 또는 통신 확인 필요")
        if row["task"] and submitted.get(row["task"]) != name:
            raise ValueError(f"{name}의 작업이 이번 회차의 접수 기록과 다릅니다.")
        if name in pending:
            pos = float(row["x"]), float(row["y"])
            if (row["task"] or row["phase"] != "IDLE" or not math.dist(pos, homes[i][:2]) <= .08
                    or not abs(math.remainder(float(row["yaw"]) - (i % 2)*math.pi, math.tau)) <= .35):
                raise ValueError(f"{name}의 출발 위치, 방향 또는 기존 작업을 확인하세요.")
    for event in rows(folder / "tasks.csv"):
        if (submitted.get(event["task"]) != event["robot"]
                or event["status"] in ("canceled", "cancelled", "failed", "killed")):
            raise ValueError("다른 요청이나 실패 이력이 있습니다. 추가 전송을 중단합니다.")
    return float(group["waffle1"]["t_s"])


def dispatch(folder, mode, batch):
    pending = set(NAMES.values())
    submitted = {}
    first = preflight(folder, mode, pending, submitted)
    # x 모드는 같은 회차에 두 번 실행해도 첫 계획을 덮어쓰지 않습니다. 부분 실패 시에도 잠금을 유지합니다.
    with (folder / "mission.json").open("x") as f:
        json.dump(dict(batch, mode=mode, start=first), f, indent=2)
    start = time.monotonic()
    with (folder / "sent.jsonl").open("x", buffering=1) as log:
        for job in sorted(batch["jobs"], key=lambda j: j["release"]):
            # release는 요청 가능 시점입니다. 앞선 응답이 늦으면 실제 전송도 늦어집니다.
            time.sleep(max(0, start + job["release"] - time.monotonic()))
            preflight(folder, mode, pending, submitted)
            sent = time.monotonic() - start
            command = [sys.executable, str(RMF / "task.py"), "patrol", job["target"], "--robot", job["robot"]]
            print(f"+{sent:.1f}초 {job['order']} 전송  {job['robot']}  {job['target']}", flush=True)
            reply = subprocess.run(command, capture_output=True, text=True, timeout=24)
            fields = reply.stdout.strip().split()
            if reply.returncode or len(fields) != 4 or fields[:2] != ["robot_task_request", job["robot"]]:
                raise ValueError(f"접수 확인 실패. {reply.stderr[-250:]} 작업 목록부터 확인하세요.")
            task = fields[2]
            if task in submitted:
                raise ValueError("작업 ID가 중복되었습니다.")
            submitted[task] = job["robot"]
            pending.remove(job["robot"])
            print(json.dumps(dict(job, task=task, sent=round(sent, 3))), file=log)
            print(f"접수 {task}", flush=True)
    print("네 건의 요청을 보냈습니다. 주행 완료는 A의 completed와 report.py에서 확인하세요.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", choices=["keep", "student"], help="원래 담당 유지 또는 내 solve 적용")
    parser.add_argument("--handoff", type=int, choices=range(61), metavar="초", default=3)
    parser.add_argument("--run", type=Path, help="현재 어댑터가 출력한 LOG 폴더")
    parser.add_argument("--send", choices=["gazebo", "nav2"], help="이 옵션을 넣을 때만 실제 요청 전송")
    parser.add_argument("--field-ready", action="store_true", help="실물 현장 확인 후에만 사용")
    args = parser.parse_args()
    if args.send and args.run is None:
        parser.error("전송하려면 --run에 현재 LOG 경로를 지정하세요.")
    if (args.send == "nav2") != args.field_ready:
        parser.error("실물 전송에는 --send nav2와 --field-ready가 함께 필요합니다.")
    try:
        if args.run and args.send and args.run.resolve().parent != (RMF / "runs").resolve():
            raise ValueError("이 설치본의 19-open-rmf/runs 아래에서 이번 회차 LOG를 선택하세요.")
        batch = plan(args.policy, args.handoff, args.run / "graph.yaml" if args.run else GRAPH)
        show(batch)
        if not args.send:
            print("계획만 확인했습니다. 이동 명령 없음.")
            return
        dispatch(args.run.resolve(), args.send, batch)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired, SyntaxError) as exc:
        raise SystemExit(f"중단  {exc}\n이미 보낸 목표는 계속될 수 있습니다. 상태 확인 전 재전송하지 마세요.") from exc


if __name__ == "__main__":
    main()
