"""두 회차의 J17 담당자, 마지막 완료 시각, 완료 시각 편차를 검사하고 비교합니다."""

import argparse
import json
from pathlib import Path

import yaml

from mission import NAMES, rows
from compare import summarize, measurements  # 20강의 동일한 CSV 해석 규칙을 사용합니다.


def read_run(folder):
    plan = json.loads((folder / "mission.json").read_text())
    sent = [json.loads(line) for line in (folder / "sent.jsonl").read_text().splitlines()]
    # 명령을 보낸 순서와 완료 순서는 다를 수 있어 작업 ID로 연결합니다.
    jobs = {item["task"]: item for item in sent}
    if len(sent) != 4 or len(jobs) != 4 or {s["robot"] for s in sent} != set(NAMES.values()):
        raise ValueError("네 대에 서로 다른 작업을 한 건씩 보낸 회차가 필요합니다.")
    goals, _, wait = summarize(folder)
    travel, nearest, counts = measurements(folder)
    ends = {}
    for event in rows(folder / "tasks.csv"):
        task = event["task"]
        if task not in jobs or event["robot"] != jobs[task]["robot"]:
            raise ValueError("계획에 없는 작업 또는 담당자 변경을 발견했습니다.")
        if event["status"] == "completed":
            if task in ends:
                raise ValueError("같은 작업의 완료가 두 번 기록됐습니다.")
            ends[task] = float(event["t_s"]) - plan["start"]
    if set(ends) != set(jobs) or min(ends.values()) < 0:
        raise ValueError("전송한 네 작업의 완료 시각을 확인하세요.")
    expected = {j["order"]: j for j in plan["jobs"]}
    if len(expected) != 4 or {j["order"] for j in sent} != {f"J{i}" for i in range(17, 21)}:
        raise ValueError("주문 번호를 확인하세요.")
    for job in sent:
        target = job["target"]
        if (target != "goal" + str(int(job["order"][1:])-16)
                or any(job[k] != v for k, v in expected[job["order"]].items())
                or goals[target][0] != job["robot"]):
            raise ValueError("주문, 배정 계획과 실제 도착 기록이 다릅니다.")
    if plan["owner"] != goals["goal1"][0]:
        raise ValueError("J17 담당자를 확인하세요.")
    domains = range(81, 85) if plan["mode"] == "gazebo" else range(51, 55)
    if set(counts) != {str(d) for d in domains}:
        raise ValueError("네 기체의 Nav2 기록이 모두 필요합니다.")
    # 편차는 이 실습에서 가장 늦은 완료와 가장 이른 완료의 차이를 뜻합니다.
    return dict(plan=plan, completed={jobs[k]["order"]: t for k, t in ends.items()},
                last=max(ends.values()), spread=max(ends.values())-min(ends.values()),
                wait=wait, distance=sum(travel.values()), nearest=nearest,
                nav=list(map(sum, zip(*counts.values()))),
                graph=yaml.safe_load((folder / "graph.yaml").read_text()))


def compare_runs(before, after):
    a, b = read_run(before), read_run(after)
    if (a["plan"]["policy"], b["plan"]["policy"]) != ("keep", "student"):
        raise ValueError("첫 번째는 keep, 두 번째는 student 회차를 지정하세요.")
    if a["graph"] != b["graph"] or any(a["plan"][k] != b["plan"][k]
            for k in ("mode", "backlog", "speed", "handoff")):
        raise ValueError("지도, 운용 모드, 남은 시간, 계산 속도와 인계 시간을 맞추세요.")
    for record in (a, b):
        p = record["plan"]
        print(f"\n{p['policy']}   완료 4/4   J17 담당 {p['owner']}")
        for job in sorted(p["jobs"], key=lambda j: j["order"]):
            actual = record["completed"][job["order"]]
            print(f"  {job['order']}  {job['robot']}  {job['target']}   "
                  f"예상 {job['predicted']:.1f}초   실제 {actual:.1f}초")
        print(f"마지막 완료 {record['last']:.1f}초   편차 {record['spread']:.1f}초   "
              f"WAIT 합계 {record['wait']:.1f}초   이동 {record['distance']:.2f}m")
        n, ok, cancel = record["nav"]
        print(f"최소 중심 간격 {record['nearest']:.3f}m   Nav2 전송 {n}, 성공 {ok}, 취소 {cancel}, 기타 {n-ok-cancel}")
    print("\n변화량은 student에서 keep을 뺀 값입니다. 음수이면 줄었습니다.")
    for key, label in (("last", "마지막 완료"), ("spread", "편차"), ("wait", "WAIT 합계")):
        print(f"{label}  {b[key]-a[key]:+.1f}초")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keep", type=Path)
    parser.add_argument("student", type=Path)
    args = parser.parse_args()
    try:
        compare_runs(args.keep, args.student)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))
