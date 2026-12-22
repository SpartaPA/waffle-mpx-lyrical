#!/usr/bin/env bash
# 20-task-allocation에서 bash check_setup.bash로 실행합니다. 설치 여부만 확인하고 주행은 시작하지 않습니다.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../19-open-rmf"
source ./env.bash
# 기본 검사는 20·21강 웹을 포함합니다. 22강은 Docker 없이 Gazebo와 Nav2만 확인합니다.
if [[ "${1:-}" == gazebo ]]; then
  bash check_setup.bash gazebo
else
  bash check_setup.bash full
fi
# 역슬래시는 다음 줄까지 한 명령으로 잇습니다. 끝에 공백을 덧붙이지 마세요.
for pkg in nav2_map_server nav2_planner nav2_navfn_planner nav2_controller \
           nav2_regulated_pure_pursuit_controller nav2_bt_navigator nav2_lifecycle_manager; do
    # 패키지 위치가 조회되지 않으면 오른쪽 중괄호의 안내를 출력한 뒤 종료합니다.
    ros2 pkg prefix "$pkg" >/dev/null || { echo "설치 필요  $pkg"; exit 1; }
done
# 따옴표로 감싼 PY 사이의 코드를 그대로 파이썬 표준 입력으로 전달합니다.
/usr/bin/python3 - <<'PY'
import arena_scan, arena_bridge, nav2_robot, fleet
from arena_map import GRAPH20
# 지도를 불러와 시작점 네 곳과 경기장 경로가 유효한지 검사합니다.
assert len(fleet.load_homes(GRAPH20)) == 4
print('[20강] 지도, 경로, Nav2 구성 확인 완료')
PY
