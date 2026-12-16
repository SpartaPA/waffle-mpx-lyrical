"""저장된 trace.csv를 다시 채점합니다. Isaac Sim 설치 없이 실행할 수 있습니다."""
import argparse
import csv
import json
from pathlib import Path

if __package__:
    from .grade import Grade
else:
    from grade import Grade


def read_value(value):
    if value == "True":
        return True
    if value == "False":
        return False
    return float(value)


def replay(folder):
    result = json.loads((folder/"result.json").read_text(encoding="utf-8"))
    grade = Grade(result["distance_m"])
    prev = 0.
    with (folder/"trace.csv").open(newline="", encoding="utf-8") as trace:
        for row in csv.DictReader(trace):
            parsed = {k: (v if k == "phase" else read_value(v)) for k, v in row.items()}
            dt = parsed["t_s"] - prev
            if dt <= 0 or dt > .05:
                raise ValueError(f"시각 순서 또는 누락된 구간을 확인하세요. {prev} → {parsed['t_s']}")
            grade.update(parsed, dt)
            prev = parsed["t_s"]
    if abs(prev-result["sim_s"]) > .001:
        raise ValueError("시뮬레이션 종료 시각과 마지막 행이 일치하지 않습니다.")
    measured = grade.report(result["task"])
    different = [k for k, v in measured.items() if v != result[k]]
    if different:
        raise ValueError(f"저장된 결과와 판정이 다릅니다. {different}")
    return measured


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    for folder in parser.parse_args().folders:
        score = replay(folder)
        print(folder.name, "일치", "PASS" if score["success"] else "RETRY",
              f"최대 상승 {score['peak_lift_mm']} mm, 운반 {score['loaded_travel_mm']} mm, "
              f"양쪽 접촉 {score['dual_contact_s']}초, 안정 {score['stable_s']}초")
