#!/usr/bin/env bash
# Inspect local dependencies only. No package installation, containers or motion.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mode="${1:-full}"
case "$mode" in
  replay|mock|web|gazebo|full|nav2|pi) ;;
  *) echo '사용법: bash check_setup.bash [replay|mock|web|gazebo|full|nav2|pi]' >&2; exit 2 ;;
esac

failed=0
check() {
  local description="$1"
  shift
  if "$@" >/dev/null; then
    printf '[확인] %s\n' "$description"
  else
    printf '[점검 필요] %s\n' "$description" >&2
    failed=1
  fi
}

if [[ "$mode" == replay ]]; then
  check '기록 재생용 Python 모듈' python3 -c 'import tkinter, yaml'
  check '예제 기록' test -r example/states.csv
else
  source ./env.bash
  check 'ROS 2 실행 도구' ros2 pkg prefix ros2launch
  if [[ "$mode" != pi ]]; then
    check 'Open-RMF Python 모듈' python3 -c 'import fleet, task'
    for executable in rmf_traffic_ros2/rmf_traffic_schedule rmf_traffic_ros2/rmf_traffic_blockade \
                      rmf_task_ros2/rmf_task_dispatcher rmf_fleet_adapter/mutex_group_supervisor; do
      package="${executable%/*}"
      prefix="$(ros2 pkg prefix "$package" 2>/dev/null || true)"
      check "$executable" test -x "$prefix/lib/$executable"
    done
  fi
fi
if [[ "$mode" == gazebo || "$mode" == full ]]; then
  check 'Gazebo Sim' gz sim --versions
  check 'Gazebo Transport와 월드 생성 모듈' python3 -c 'import gazebo_robot, gazebo_world'
  check 'Waffle 메시' test -r ../../turtlebot3_manipulation_description/meshes/turtlebot3_waffle_pi/base.stl
fi
if [[ "$mode" == web || "$mode" == full ]]; then
  check '웹 지도와 관제 모듈' python3 -c 'import web_map, classroom'
  check '웹 이미지 실행 환경 (amd64)' test "$(uname -m)" = x86_64
  check 'Docker 데몬 접근' docker info
  check 'Docker Compose와 설정' env ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml config --quiet
  check 'Compose의 --wait 지원' bash -c 'docker compose up --help | grep -q -- --wait'
fi
if [[ "$mode" == nav2 || "$mode" == pi ]]; then
  check 'Waffle 워크스페이스' ros2 pkg prefix turtlebot3_manipulation_bringup
  check '기체 이름 설정 모듈' python3 -c 'from waffle_identity import DOMAINS, RMF_DOMAIN'
  if [[ "$mode" == nav2 ]]; then
    check 'Nav2와 TF Python 모듈' python3 -c 'import nav2_robot'
    check 'Nav2 실행 패키지' ros2 pkg prefix nav2_bringup
    check 'RViz' ros2 pkg prefix rviz2
  else
    check '하드웨어 드라이버' ros2 pkg prefix turtlebot3_manipulation_hardware
    check 'LDS 드라이버' ros2 pkg prefix coin_d4_driver
    check 'D435 드라이버' ros2 pkg prefix realsense2_camera
  fi
fi
if [[ "$mode" == replay || "$mode" == gazebo || "$mode" == full ]]; then
  check '그래픽 세션' test -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}"
fi
if (( failed )); then
  echo 'INSTALL.md에서 표시된 항목의 설치 방법을 확인하세요.' >&2
  exit 1
fi
echo "[$mode] 설치 항목 확인 완료"
