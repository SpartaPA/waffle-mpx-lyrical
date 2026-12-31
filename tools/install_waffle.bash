#!/usr/bin/env bash
# ROS 2 Lyrical 기본 설치 후 사용. 패키지 설치와 빌드만 수행하고 장치는 기동하지 않습니다.
set -eo pipefail
role=${1:-}
case "$role" in
  pi|pi-base|laptop) ;;
  *) echo '사용법  bash src/tools/install_waffle.bash pi|pi-base|laptop [--plan]' >&2; exit 2 ;;
esac
[[ $# == 1 || ( $# == 2 && "$2" == --plan ) ]] || exit 2
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
ws=$(dirname "$repo")
if [[ "$repo" != "$ws/src" || -e "$repo/install/local_setup.bash" ]]; then
  echo '새 워크스페이스의 src에 복제하세요. 이전 빌드 폴더가 섞인 경우 docs/real_robots.md를 참조하세요.' >&2
  exit 1
fi
source /opt/ros/lyrical/setup.bash
jobs=${WAFFLE_JOBS:-2}
[[ "$jobs" =~ ^[1-9][0-9]*$ ]] || { echo 'WAFFLE_JOBS는 양의 정수입니다.' >&2; exit 2; }
export MAKEFLAGS="-j$jobs" CMAKE_BUILD_PARALLEL_LEVEL="$jobs"
carto="$HOME/carto_ws"
packages=(ros-lyrical-rmw-fastrtps-cpp liblua5.2-dev python3-yaml python3-numpy)
if [[ "$role" == laptop ]]; then
  packages+=(ros-lyrical-ros2launch ros-lyrical-rmf-traffic-ros2 ros-lyrical-rmf-task-ros2
    ros-lyrical-rmf-fleet-adapter ros-lyrical-rmf-fleet-adapter-python ros-lyrical-rmf-fleet-msgs
    ros-lyrical-rmf-task-msgs ros-lyrical-rmf-traffic-msgs ros-lyrical-rmf-building-map-msgs
    ros-lyrical-rviz2 ros-lyrical-nav2-bringup ros-lyrical-tf2-ros-py
    ros-lyrical-ament-cmake ros-lyrical-ament-cmake-python ros-lyrical-xacro python3-pil python3-tk)
else
  packages+=(ros-lyrical-navigation2 ros-lyrical-nav2-bringup)
  if [[ "$role" == pi-base ]]; then packages+=(ros-lyrical-turtlebot3-msgs ros-lyrical-message-filters); fi
fi
if [[ "${2:-}" != --plan ]]; then
  sudo apt-get update
fi
# 이전에 이 절차로 빌드한 소스가 있으면 같은 환경을 계속 사용합니다.
method=apt
for pkg in cartographer cartographer-ros cartographer-ros-msgs; do
  candidate=$(LC_ALL=C apt-cache policy "ros-lyrical-$pkg" | awk '/Candidate:/ {print $2}')
  if [[ -z "$candidate" || "$candidate" == '(none)' ]]; then method=source; fi
done
if [[ -f "$carto/install/local_setup.bash" ]]; then method=source; fi
if [[ "$role" == laptop ]]; then method=skip; fi
echo "장치 $role / Cartographer $method / 빌드 $ws / 작업 수 $jobs"
if [[ "${2:-}" == --plan ]]; then exit 0; fi
sudo apt-get install -y "${packages[@]}"
if [[ "$role" == laptop ]]; then
  # 노트북에서 기체별 도메인 모듈과 RViz용 모델을 빌드합니다. SLAM과 주행 드라이버는 Pi에 설치합니다.
  cd "$ws"
  colcon build --symlink-install --paths src/turtlebot3_manipulation_bringup src/turtlebot3_manipulation_description --cmake-args -DBUILD_TESTING=OFF
  source src/tools/lyrical_env.bash
  bash src/lessons/19-open-rmf/check_setup.bash nav2
  exit 0
fi
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then sudo rosdep init; fi
rosdep update --rosdistro lyrical

prepare_source() {
  local name=$1 revision=$2 patch="$repo/tools/cartographer/$1.patch"
  if [[ ! -e "$name" ]]; then
    git clone --single-branch -b ros2 "https://github.com/ros2/$name.git" "$name"
    git -C "$name" checkout --detach "$revision"
  fi
  if [[ ! -d "$name/.git" || "$(git -C "$name" rev-parse HEAD)" != "$revision" ]]; then
    echo "$PWD/$name 버전이 다릅니다. 기존 작업을 보존하고 docs/install.md 2.2절을 확인하세요." >&2
    return 1
  fi
  if ! git -C "$name" apply --reverse --check "$patch" 2>/dev/null; then
    git -C "$name" apply --check "$patch"
    git -C "$name" apply "$patch"
  fi
}

skip=()
if [[ "$method" == source ]]; then
  mkdir -p "$carto/src"
  cd "$carto/src"
  prepare_source cartographer 1489fc933b6e0b1da936ca08af462abe559dd02e
  prepare_source cartographer_ros 743345256b43a7fd95765d40c7332b6f31ab66bb
  cd "$carto"
  rosdep install --from-paths src/cartographer src/cartographer_ros/cartographer_ros_msgs \
    src/cartographer_ros/cartographer_ros --ignore-src --rosdistro lyrical -y
  colcon build --executor sequential --packages-up-to cartographer_ros --cmake-args -DBUILD_TESTING=OFF
  source install/setup.bash
  skip=(--skip-keys 'cartographer cartographer_ros cartographer_ros_msgs')
else
  sudo apt-get install -y ros-lyrical-cartographer ros-lyrical-cartographer-ros ros-lyrical-cartographer-ros-msgs
fi
cd "$ws"
rosdep install --from-paths src --ignore-src --rosdistro lyrical -y "${skip[@]}"
colcon build --symlink-install --executor sequential --cmake-args -DBUILD_TESTING=OFF
if [[ "$role" == pi-base ]]; then
  # 일부 Lyrical 배포본은 libturtlebot3_node_lib.so가 빠져 있어 실행 파일만으로는
  # 정상 설치를 확인할 수 없습니다. 정적 링크를 적용한 공식 소스를 별도 빌드합니다.
  source install/local_setup.bash
  revision=b29229d27a3d362132aff7665d3d249759c15bcb
  mkdir -p "$ws/.tb3_base"
  cd "$ws/.tb3_base"
  if [[ ! -e turtlebot3 ]]; then
    git init -q turtlebot3
    git -C turtlebot3 remote add origin https://github.com/ROBOTIS-GIT/turtlebot3.git
  fi
  if [[ ! -d turtlebot3/.git ]] || [[ "$(git -C turtlebot3 remote get-url origin)" != https://github.com/ROBOTIS-GIT/turtlebot3.git ]]; then
    echo '기본형 소스 폴더를 확인하세요.' >&2
    exit 1
  fi
  if ! git -C turtlebot3 rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C turtlebot3 fetch --depth 1 origin "$revision"
    git -C turtlebot3 checkout --detach "$revision"
  fi
  if [[ "$(git -C turtlebot3 rev-parse HEAD)" != "$revision" ]] || [[ -n "$(git -C turtlebot3 status --porcelain)" ]]; then
    echo '기본형 드라이버 버전이나 수정 내역을 확인하세요.' >&2
    exit 1
  fi
  colcon build --executor sequential --paths turtlebot3/turtlebot3_node --cmake-args -DBUILD_TESTING=OFF
  cd "$ws"
fi
source src/tools/lyrical_env.bash
bash src/lessons/19-open-rmf/check_setup.bash "$role"
