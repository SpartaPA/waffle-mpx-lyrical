"""학생용 Python 실습. 시작할 때 python3 lab.py 19 를 실행하세요."""

import argparse
import copy
import csv
import difflib
import html
import json
import math
import runpy
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def matches(a, b):
    """숫자 반올림 오차만 허용합니다. True와 숫자 1은 구별합니다."""
    if type(a) in (int, float) and type(b) in (int, float):
        return math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(matches(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(matches(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def evaluate(solve, cases):
    rows = []
    for case in cases:
        kwargs = copy.deepcopy(case["inputs"])
        try:
            value = solve(**kwargs)
            dump(value)
            passed = matches(value, case["expected"])
        except Exception as exc:
            value, passed = f"{type(exc).__name__} · {exc}", False
            traceback.print_exc(limit=-2)
        rows.append(dict(case, result=value, passed=passed))
    return rows


def replay(path, solve):
    """19강에서 생성한 states.csv를 시각별로 묶어 다시 판정합니다."""
    frames = {}
    with path.open(encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            frames.setdefault(row["t_s"], []).append(
                [row["robot"], row["phase"], row["claimant_C"]]
            )
    if not frames:
        raise ValueError("states.csv에 데이터가 없습니다.")
    output = ROOT / "results" / "19-replay.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["시각(초)", "기체별 상태"])
        for stamp, robots in frames.items():
            writer.writerow([float(stamp), dump(solve(robots))])
    print(f"{len(frames)}개 시각의 판정 결과를 {output}에 저장했습니다.")


def save_report(code, task, rows, custom, changed):
    folder = ROOT / "results"
    result = {"lesson": code, "cases": rows, "experiment": custom}
    (folder / f"{code}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    escape = html.escape
    fmt = lambda x: escape(dump(x))
    passed = sum(row["passed"] for row in rows)
    table = []
    for r in rows:
        status = "통과" if r["passed"] else "수정 필요"
        table.append(f'<tr><th>{escape(r["name"])}</th><td>{fmt(r["initial"])}</td>'
                     f'<td>{fmt(r["result"])}</td><td>{fmt(r["expected"])}</td>'
                     f'<td class="s{int(r["passed"])}">{status}</td></tr>')
    page = f"""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(task['title'])} 실행 결과</title>
<style>
body{{max-width:960px;margin:35px auto;padding:0 20px;font:16px/1.6 system-ui;color:#172c40;word-break:keep-all}}
a{{color:#126197}} h1{{font-size:25px}} h2{{margin-top:26px;font-size:19px}}
img{{max-width:100%;width:520px}} pre{{overflow:auto;padding:16px;background:#edf4f8}}
section{{overflow-x:auto}} table{{border-collapse:collapse;width:100%}} th,td{{padding:10px;text-align:left;border-bottom:1px solid #c4d1da;overflow-wrap:anywhere;min-width:95px}}
thead{{background:#1e3c55;color:white}} .s1{{color:#006544}} .s0{{color:#a62e12}}
</style>
<a href="../index.html#{code}">실습 화면</a>
<h1>{escape(task['title'])}</h1>
<img src="../{task['path']}" alt="{task['caption']}"><p>{task['caption']}</p>
<h2>기본 시험 {passed} / {len(rows)} 통과</h2>
<p>{escape(task['goal'])}</p><section><table>
<thead><tr><th>조건</th><th>시작 코드</th><th>현재 코드</th><th>기대값</th><th>판정</th></tr></thead>
<tbody>{''.join(table)}</tbody></table></section>
<h2>직접 바꾼 입력</h2><p>{escape(task['tune'])}</p>
<pre>{escape(json.dumps(custom, ensure_ascii=False, indent=2))}</pre>
<h2>시작 코드에서 수정한 부분</h2><pre>{escape(changed or '아직 코드를 수정하지 않았습니다.')}</pre>
<p>기본 시험은 공개된 입력만 검사합니다. 직접 바꾼 입력은 예상한 결과와 별도로 비교하세요.</p></html>"""
    (folder / f"{code}.html").write_text(page, encoding="utf-8")


def run(code, log=None):
    task = read(ROOT / "tasks.json")[code]
    cases = read(ROOT / "tests" / "cases" / f"{code}.json")
    starter = ROOT / "starter" / f"{code}.py"
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    script = work / starter.name
    extra = work / f"{code}.json"
    if not script.exists():
        with script.open("x", encoding="utf-8") as fp:
            fp.write(starter.read_text(encoding="utf-8"))
    if not extra.exists():
        with extra.open("x", encoding="utf-8") as fp:
            json.dump(cases[0]["inputs"], fp, ensure_ascii=False, indent=2)
            fp.write("\n")
    print(f"\n{task['title']}  ·  {task['plant']}")
    print(task["detail"])
    print(f"수정할 파일    work/{code}.py")
    print(f"실험할 입력    work/{code}.json")
    print(f"다시 실행      python3 lab.py {code}\n")
    solve = runpy.run_path(str(script)).get("solve")
    if not callable(solve):
        raise ValueError("solve 함수를 찾을 수 없습니다. 함수 이름을 확인하세요.")
    rows = evaluate(solve, cases)
    for row in rows:
        status = "통과" if row["passed"] else "수정 필요"
        print(f"[{status}] {row['name']}")
        if not row["passed"]:
            print("  입력   ", dump(row["inputs"]))
        print("  내 출력", dump(row["result"]), "   기대값", dump(row["expected"]))
    inputs = read(extra)
    experiment = {"input": inputs}
    try:
        experiment["output"] = solve(**copy.deepcopy(inputs))
        dump(experiment)
    except Exception as exc:
        experiment["error"] = f"{type(exc).__name__} · {exc}"
        experiment.pop("output", None)
    print("\n직접 실험", dump(experiment))
    print(task["tune"])
    diff = "".join(difflib.unified_diff(
        starter.read_text(encoding="utf-8").splitlines(True),
        script.read_text(encoding="utf-8").splitlines(True),
        fromfile=f"starter/{code}.py", tofile=f"work/{code}.py"
    ))
    save_report(code, task, rows, experiment, diff)
    passed = sum(row["passed"] for row in rows)
    print(f"\n기본 시험 {passed}/{len(rows)} 통과   ·   결과 비교 results/{code}.html")
    if log:
        replay(log, solve)
    if "error" in experiment:
        print("직접 실험에 실패했습니다. JSON의 항목과 함수 인자를 확인하세요.")
        return 2
    if passed == len(rows):
        print("기본 시험을 통과했습니다. 입력 한 가지를 바꿔 새 결과를 예측하고 확인하세요.")
        return 0
    print("수정이 필요합니다. 첫 실행에서 일부 시험이 실패하는 것은 정상입니다.")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = read(ROOT / "tasks.json")
    parser.add_argument("lesson", nargs="?", choices=list(tasks))
    parser.add_argument("--log", type=Path, help="19강의 states.csv 경로")
    args = parser.parse_args()
    if args.log and args.lesson != "19":
        parser.error("--log는 19강의 상태 기록에 사용합니다.")
    if not args.lesson:
        print("실행 예시    python3 lab.py 19\n")
        for task in tasks.values():
            print(f"{task['title']}   ·   {task['topic']}")
        return 0
    try:
        return run(args.lesson, args.log)
    except Exception as exc:
        traceback.print_exc(limit=-3)
        print(f"\n실행 오류 · {exc}\nwork/{args.lesson}.py와 work/{args.lesson}.json을 확인하세요.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
