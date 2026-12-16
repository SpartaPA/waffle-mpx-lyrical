"""Isaac Sim 6.1 · Waffle 집기, 후진 운반, 바닥에 내려놓기."""
import argparse
import hashlib
import json
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
import runpy
import shutil
import sys
import traceback

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
REPO = LAB.parents[1]
sys.path[:0] = [str(LAB), str(REPO / "sim"), str(REPO / "learning")]
from factory import SITES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", choices=SITES, default="parcel")
    parser.add_argument("--part", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--grams", type=float, default=8.)
    parser.add_argument("--distance", type=float, default=.52)
    parser.add_argument("--task", choices=("pick", "drive", "full"), default="full")
    parser.add_argument("--scene", type=Path, default=HERE/"assets/scene.usda")
    parser.add_argument("--out", type=Path, help="새 결과 폴더")
    parser.add_argument("--show", action="store_true", help="Isaac Sim 창 열기")
    parser.add_argument("--record", action="store_true", help="실행 화면을 MP4로 저장 (ffmpeg 필요)")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--init", action="store_true", help="학생 파일만 준비하고 종료")
    src.add_argument("--policy", type=Path, help="직접 작성한 Python 파일")
    args = parser.parse_args()
    if not 3 <= args.grams <= 20 or not .45 <= args.distance <= .75:
        parser.error("질량은 3~20 g, 후진 거리는 0.45~0.75 m 범위에서 정하세요.")
    policy = LAB / "work/isaac_pick.py"
    if args.policy:
        policy = args.policy.resolve()
    elif not policy.exists():
        policy.parent.mkdir(exist_ok=True)
        with policy.open("x", encoding="utf-8") as f:
            f.write((HERE/"starter.py").read_text(encoding="utf-8"))
    print("제어 코드", policy, flush=True)
    if args.init:
        return
    if not args.scene.is_file() or not policy.is_file():
        parser.error("장면 또는 제어 코드 파일이 없습니다.")
    if args.record and not shutil.which("ffmpeg"):
        parser.error("영상 저장에는 ffmpeg가 필요합니다.")
    try:
        from isaacsim import SimulationApp
    except ModuleNotFoundError as exc:
        parser.error(f"Isaac Sim 전용 Python으로 실행하세요. isaac/README.md 참고 ({exc})")
    out = args.out or LAB / "results/isaac" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    args.out = out.resolve()
    if args.out.exists():
        parser.error("--out은 아직 없는 폴더로 지정하세요. 이전 결과를 보존합니다.")
    args.out.mkdir(parents=True)
    snapshot = args.out/"policy.py"
    shutil.copyfile(policy, snapshot)
    code = runpy.run_path(str(snapshot))
    for name in ("pick", "drive", "place"):
        if not callable(code.get(name)):
            parser.error(f"{name} 함수를 확인하세요.")
    print("저장 위치", args.out, flush=True)
    app = SimulationApp({"headless": not args.show, "disable_viewport_updates": not args.show,
                         "width": 960, "height": 540, "anti_aliasing": 2})
    status = 2
    try:
        from exercise import run
        result = run(app, args, code)
        result.update(task=args.task, site=args.site, part=args.part,
                      label=SITES[args.site][2][args.part-1], grams=args.grams,
                      distance_m=args.distance, isaacsim=version("isaacsim"),
                      policy_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest())
        report = json.dumps(result, ensure_ascii=False, indent=2)
        (args.out/"result.json").write_text(report + "\n", encoding="utf-8")
        print(report, flush=True)
        status = 0 if result["success"] else 1
        print("PASS" if status == 0 else "RETRY", args.out, flush=True)
        if status:
            if not result["picked"]:
                print("pick()에서 집게를 닫은 뒤 25 mm 이상 올리고 양쪽 접촉을 유지하세요.")
            elif not result["transported"]:
                print("drive()의 후진 방향과 속도, 주행 중 집게 접촉을 확인하세요.")
            elif not result["released_low"]:
                print("place()에서 초록 구역 위로 충분히 낮춘 다음 집게를 여세요.")
            else:
                print("집게를 완전히 열고 팔을 회수한 뒤 물체가 안정되는지 확인하세요.")
    except BaseException:
        traceback.print_exc()
    finally:
        app.close(exit_code=status)
    raise SystemExit(status)


if __name__ == "__main__":
    main()
