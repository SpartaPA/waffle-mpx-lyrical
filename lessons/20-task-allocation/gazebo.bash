#!/usr/bin/env bash
# One laptop, Gazebo only. No hardware client is started.
# 터미널 A에서 bash gazebo.bash를 실행하세요. 다른 관제 도메인을 쓰려면 예를 들어 bash gazebo.bash 61을 입력합니다.
# -e는 명령 실패 시 중단하고 pipefail은 파이프 중간에서 난 실패도 전달합니다.
set -eo pipefail
# 현재 스크립트 경로에서 출발해 두 실습이 함께 쓰는 실행기 폴더로 이동합니다.
cd "$(dirname "${BASH_SOURCE[0]}")/../19-open-rmf"
source ./env.bash
# export한 값은 아래 실행기와 자식 프로세스에 전달됩니다. 요청용 터미널 B에도 같은 RMW를 설정하세요.
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
# 첫 인자는 관제 도메인입니다. 생략하면 19를 씁니다. 로봇 수는 4대로 고정하고 Nav2는 81~84로 격리합니다.
# READY gazebo까지 기다리세요. exec는 현재 셸을 실행기로 교체합니다. 종료는 이 창에서 Ctrl+C입니다.
exec /usr/bin/python3 demo.py --robots 4 --arena --gazebo --web --domain "${1:-19}"
