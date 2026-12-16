"""Rebuild the portable Waffle scene from sim/scene.py output (requires pxr)."""
import argparse
from pathlib import Path

from pxr import Sdf


def pack(source, dest):
    dest.mkdir(exist_ok=True, parents=True)
    model = Sdf.Layer.FindOrOpen(str(source / "waffle.usda"))
    stage = Sdf.Layer.FindOrOpen(str(source / "scene.usda"))
    if model is None or stage is None:
        raise FileNotFoundError("scene.usda와 waffle.usda가 모두 필요합니다.")
    if any(model.GetExternalReferences()):
        raise ValueError("외부 리소스가 있는 모델입니다. 먼저 참조를 확인하세요.")
    model.documentation = "Waffle + OpenMANIPULATOR-X converted from turtlebot3_manipulation_description."
    if not model.Export(str(dest / "waffle.usdc")):
        raise RuntimeError("모델 변환 실패")
    if stage.GetPrimAtPath("/Render"):
        del stage.rootPrims["Render"]
    stage.GetPrimAtPath("/World/Robot").referenceList.prependedItems = [Sdf.Reference("./waffle.usdc")]
    scene = dest / "scene.usda"
    if not stage.Export(str(scene)):
        raise RuntimeError("장면 변환 실패")
    scene.write_text(scene.read_text().rstrip() + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    pack(args.source.resolve(), args.dest.resolve())
