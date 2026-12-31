#!/usr/bin/env bash
# Inspect local dependencies only. No package installation, containers or motion.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
# bash check_setup.bash full로 전체 모의 환경을 확인합니다. 인자를 생략해도 full입니다.
mode="${1:-full}"
case "$mode" in
  replay|mock|web|gazebo|full|nav2|pi|pi-base) ;;
  *) echo '사용법: bash check_setup.bash [replay|mock|web|gazebo|full|nav2|pi|pi-base]' >&2; exit 2 ;;
esac

failed=0
# 첫 인자는 학생에게 표시할 이름입니다. shift로 이름을 빼고 나머지 인자들을 명령으로 실행합니다.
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

# replay는 저장 기록 재생만 점검합니다. 다른 모드에서는 ROS를 먼저 불러옵니다.
if [[ "$mode" == replay ]]; then
  check '기록 재생용 Python 모듈' python3 -c 'import tkinter, yaml'
  check '예제 기록' test -r example/states.csv
else
  source ./env.bash
  check 'ROS 2 실행 도구' ros2 pkg prefix ros2launch
  if [[ "$mode" != pi && "$mode" != pi-base ]]; then
    check 'Open-RMF Python 모듈' python3 -c 'import fleet, task'
    for executable in rmf_traffic_ros2/rmf_traffic_schedule rmf_traffic_ros2/rmf_traffic_blockade \
                      rmf_task_ros2/rmf_task_dispatcher rmf_fleet_adapter/mutex_group_supervisor; do
      # 마지막 슬래시부터 뒤를 떼어 패키지 이름만 얻습니다. prefix는 그 패키지의 설치 경로입니다.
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
# 실습 웹과 Docker Compose가 준비됐는지 확인합니다. 컨테이너를 실행하는 단계는 demo.py에 있습니다.
if [[ "$mode" == web || "$mode" == full ]]; then
  check '웹 지도와 관제 모듈' python3 -c 'import web_map, classroom'
  check '웹 이미지 실행 환경 (amd64)' test "$(uname -m)" = x86_64
  check 'Docker 데몬 접근' docker info
  check 'Docker Compose와 설정' env ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml config --quiet
  check 'Compose의 --wait 지원' bash -c 'docker compose up --help | grep -q -- --wait'
fi
# 실기체 실습에서는 노트북에서 nav2, 각 라즈베리파이에서 pi로 필요한 패키지를 확인합니다.
if [[ "$mode" == nav2 || "$mode" == pi || "$mode" == pi-base ]]; then
  check 'Waffle 워크스페이스' ros2 pkg prefix turtlebot3_manipulation_bringup
  check '기체 이름 설정 모듈' python3 -c 'from waffle_identity import DOMAINS, RMF_DOMAIN, check_ports, team_domains'
  if [[ "$mode" == nav2 ]]; then
    check 'Nav2와 TF Python 모듈' python3 -c 'import nav2_robot'
    check 'Nav2 실행 패키지' ros2 pkg prefix nav2_bringup
    check 'RViz' ros2 pkg prefix rviz2
  else
    # 기본 설치 검사는 장치 없이 수행합니다. 센서와 주행 가능 여부는 현장 확인이 필요합니다.
    for item in cartographer_ros/cartographer_occupancy_grid_node \
                turtlebot3_manipulation_cartographer/online_node nav2_controller/controller_server \
                nav2_planner/planner_server nav2_amcl/amcl nav2_bt_navigator/bt_navigator \
                nav2_map_server/map_saver_cli coin_d4_driver/single_coin_d4_node; do
      pkg="${item%/*}"
      prefix="$(ros2 pkg prefix "$pkg" 2>/dev/null || true)"
      check "$item" test -x "$prefix/lib/$item"
    done
    for pkg in nav2_bringup nav2_mppi_controller nav2_collision_monitor nav2_velocity_smoother; do
      check "$pkg" ros2 pkg prefix "$pkg"
    done
    check 'Nav2 파라미터와 차체 형상' python3 ../../tools/check_navigation.py
    if [[ "$mode" == pi-base ]]; then
      prefix="$(ros2 pkg prefix turtlebot3_node 2>/dev/null || true)"
      check '기본 Waffle Pi 드라이버' test -x "$prefix/lib/turtlebot3_node/turtlebot3_ros"
      check '기본 드라이버 라이브러리 로드' "$prefix/lib/turtlebot3_node/turtlebot3_ros" -h
      check '기본 기체 브링업' ros2 launch turtlebot3_manipulation_bringup base.launch.py --show-args
      prefix="$(ros2 pkg prefix turtlebot3_manipulation_bringup 2>/dev/null || true)"
      check '바퀴 명령 만료 처리' test -x "$prefix/lib/turtlebot3_manipulation_bringup/base_cmd_timeout"
    else
      check '팔 장착형 브링업' ros2 launch turtlebot3_manipulation_bringup robot.launch.py --show-args
      check '하드웨어 드라이버' ros2 pkg prefix turtlebot3_manipulation_hardware
      check 'D435 드라이버' ros2 pkg prefix realsense2_camera
    fi
    prefix="$(ros2 pkg prefix coin_d4_driver 2>/dev/null || true)"
    check 'LDS 드라이버 설정' test -r "$prefix/share/coin_d4_driver/params/single_lidar_node.yaml"
  fi
fi
if [[ "$mode" == replay || "$mode" == gazebo || "$mode" == full ]]; then
  check '그래픽 세션' test -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}"
fi
# 개별 검사에 실패한 항목이 있으면 종료 코드 1을 반환해 다음 단계에서 감지할 수 있게 합니다.
if (( failed )); then
  echo 'INSTALL.md에서 표시된 항목의 설치 방법을 확인하세요.' >&2
  exit 1
fi
echo "[$mode] 설치 항목 확인 완료"
