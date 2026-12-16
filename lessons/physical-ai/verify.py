"""Check the classroom bundle offline, including the relative lesson links."""

import csv
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise SystemExit(f"확인 필요: {message}")


def main():
    with (ROOT / "SOURCES.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.reader(source))[1:]
    for name, *_, checksum in rows:
        path = ROOT / name
        require(path.is_file(), name)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == checksum, name)

    scenes = sorted((ROOT / "scenes").glob("*.usda"))
    models = set(ROOT.glob("models/*/model.usdc"))
    require(len(scenes) == len(models) == 16, "장면 및 모델 개수")
    used = set()
    for scene in scenes:
        refs = re.findall(r"@([^@]+)@", scene.read_text(encoding="utf-8"))
        require(len(refs) == 4, scene.name)
        used.update((scene.parent / ref).resolve() for ref in refs)
    require(used == models, "장면에 연결된 모델 경로")

    script = (ROOT / "lessons.js").read_text(encoding="utf-8")
    lessons = json.loads(script.split("=", 1)[1].strip().rstrip(";"))
    codes = [str(i) for i in range(19, 27)]
    codes += [f"{module:02}-{i:02}" for module in range(4, 8) for i in range(1, 9)]
    require(list(lessons) == codes, "실습 번호 또는 순서")
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    require('src="lessons.js"' in html, "실습 목록 연결")
    tasks = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))
    require(list(tasks) == codes, "코드 실습 목록")
    for name in ("lab.py", "factory.py"):
        require((ROOT / name).is_file(), name)
    guides = [ROOT / "README.md", ROOT / "industry" / "README.md"]
    for page, code in enumerate(codes, 1):
        lesson = lessons[code]
        task = tasks[code]
        for name in (f"starter/{code}.py", f"tests/cases/{code}.json", task["path"]):
            require((ROOT / name).is_file(), name)
        guide = ROOT / "guides" / f"{code}.md"
        guides.append(guide)
        content = guide.read_text(encoding="utf-8")
        video = f"media/v{lesson['video']}.mp4"
        asset = lesson["asset"]
        if asset.isdigit():
            preview = f"previews/{asset}.jpg"
        elif asset.startswith("q"):
            preview = f"inspection/{asset[1:]}.jpg"
        else:
            preview = f"media/{asset}.png"
        for label in (lesson["title"], video, preview, f"worksheets.pdf#page={page}"):
            require(label in content, f"{code} - {label}")
    guides.extend([ROOT / "isaac" / "README.md", ROOT / "isaac" / "evidence" / "README.md"])
    for guide in guides:
        for link in re.findall(r"\]\(([^)]+)\)", guide.read_text(encoding="utf-8")):
            url = urlsplit(link)
            if not url.scheme and url.path:
                require((guide.parent / unquote(url.path)).is_file(), f"{guide.name} - {link}")

    for i in range(10):
        video = ROOT / "media" / f"v{i}.mp4"
        with video.open("rb") as stream:
            require(stream.read(8)[4:] == b"ftyp", video.name)
    print(f"확인 완료: 실습 {len(codes)}개, 영상 10개, 기본 장면 16개, 산업 장면 32개, 코드 과제 40개, 원본 {len(rows)}개")


if __name__ == "__main__":
    main()
