"""Export a standalone Gazebo world using the same generator as the class."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "19-open-rmf"))
from gazebo_world import build_world

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if any((folder/name).exists() for name in ["floor.png", "arena_1216_final.sdf"]):
        parser.error("기존 파일을 보존하려면 새 폴더를 지정하세요.")
    print(build_world(folder, 4, arena20=True))
