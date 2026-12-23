#!/usr/bin/env bash
# 23강 전용 실행기. A와 B, C가 같은 관제 도메인을 보도록 한 곳에서 설정합니다.
set -eo pipefail
cd "$(dirname "$0")"
if [[ ! "$2" =~ ^6[1-6]$ ]]; then
  echo '관제 도메인을 적으세요. 예) bash run.bash start 61 (1~6팀은 61~66)' >&2
  exit 2
fi
source ../19-open-rmf/env.bash
unset ROS_LOCALHOST_ONLY WAFFLE_NAME
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID="$2"
cmd="$1"
shift 2
case "$cmd" in
  check)
    bash ../20-task-allocation/check_setup.bash gazebo
    exec /usr/bin/python3 -m unittest -v test_formation ;;
  start)
    /usr/bin/python3 formation.py check
    exec /usr/bin/python3 ../19-open-rmf/demo.py --robots 4 --arena --gazebo --domain "$ROS_DOMAIN_ID" ;;
  drive|home)
    /usr/bin/python3 ../20-task-allocation/check_nav2.py
    exec /usr/bin/python3 -u formation.py "$cmd" "$@" ;;
  web|plan|report) exec /usr/bin/python3 -u formation.py "$cmd" "$@" ;;
  *) echo '사용법  bash run.bash {check|start|web|plan|drive|report|home} 61' >&2; exit 2 ;;
esac
