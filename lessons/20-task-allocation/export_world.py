"""Export a standalone Gazebo world using the same generator as the class."""
# 예시  python3 export_world.py /tmp/waffle-arena-20
# 월드와 바닥 이미지만 생성합니다. RMF와 Nav2까지 함께 실행하려면 bash gazebo.bash를 쓰세요.

import argparse
from pathlib import Path
import sys

# 부모 경로에서 공통 월드 생성기를 찾습니다. 시뮬레이션과 내보내기가 같은 코드를 사용합니다.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "19-open-rmf"))
from gazebo_world import build_world

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    # any는 기존 출력 파일이 하나라도 있으면 참입니다. 그때는 새 폴더를 지정하세요.
    if any((folder/name).exists() for name in ["floor.png", "arena_1216_final.sdf"]):
        parser.error("기존 파일을 보존하려면 새 폴더를 지정하세요.")
    # 두 번째 인자는 기체 수입니다. arena20=True로 제공된 경기장을 선택합니다.
    print(build_world(folder, 4, arena20=True))
