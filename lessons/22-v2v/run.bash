#!/usr/bin/env bash
# 21강과 같은 경기장입니다. 22강 웹은 localhost:3022에서 따로 실행합니다.
set -eo pipefail
cd "$(dirname "$0")"
source ../19-open-rmf/env.bash
unset ROS_LOCALHOST_ONLY WAFFLE_NAME
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID="${2:-61}"
if [[ ! "$ROS_DOMAIN_ID" =~ ^6[1-6]$ ]]; then
  echo "1~6팀의 관제 번호 61~66을 입력하세요." >&2
  exit 2
fi
case "${1:-}" in
  check)
    bash ../20-task-allocation/check_setup.bash gazebo
    /usr/bin/python3 -c 'import share; print("[22강] 상태 공유 모듈 확인 완료")'
    exec /usr/bin/python3 -m unittest -v test_v2v ;;
  start)
    # --web을 빼면 19강 Docker 없이 Gazebo, RMF, Nav2 네 세트가 함께 실행됩니다.
    /usr/bin/python3 session.py check
    exec /usr/bin/python3 ../19-open-rmf/demo.py --robots 4 --arena --gazebo --domain "$ROS_DOMAIN_ID" ;;
  share)
    shift
    if [[ $# -gt 0 ]]; then shift; fi
    exec /usr/bin/python3 -u share.py "$@" ;;
  drive)
    # drive만 주행을 요청합니다. 첫 요청 전에 네 도메인의 Nav2를 확인합니다.
    /usr/bin/python3 ../20-task-allocation/check_nav2.py
    exec /usr/bin/python3 session.py drive ;;
  *) echo "사용법  bash run.bash {check|start|share|drive} 61" >&2; exit 2 ;;
esac
