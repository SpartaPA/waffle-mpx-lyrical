#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../19-open-rmf"
source ./env.bash
bash check_setup.bash full
for pkg in nav2_map_server nav2_planner nav2_navfn_planner nav2_controller \
           nav2_regulated_pure_pursuit_controller nav2_bt_navigator nav2_lifecycle_manager; do
    ros2 pkg prefix "$pkg" >/dev/null || { echo "설치 필요  $pkg"; exit 1; }
done
/usr/bin/python3 - <<'PY'
import arena_scan, arena_bridge, nav2_robot, fleet
from arena_map import GRAPH20
assert len(fleet.load_homes(GRAPH20)) == 4
print('[20강] 지도, 경로, Nav2 구성 확인 완료')
PY
