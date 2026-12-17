#!/usr/bin/env bash
# One physical robot domain per invocation. No goal or initial pose is sent.
# 관제 노트북에서 먼저 bash real_nav2.bash waffle1 --check로 설정만 검사합니다.
# 실행할 때는 호기별로 터미널을 따로 열고 마지막 --check를 생략합니다. 각 Pi의 브링업 이름과 맞추세요.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
# $#은 인자 개수, $1은 첫 인자입니다. 정규식의 ^와 $는 전체 이름이 waffle1~4인지 검사합니다.
if [[ $# -lt 1 || $# -gt 2 || ! "$1" =~ ^waffle[1-4]$ || ( $# == 2 && "$2" != "--check" ) ]]; then
  echo '사용법: bash real_nav2.bash waffle1 [--check]' >&2
  exit 2
fi
# source로 현재 셸에 이름과 실물 도메인(51~54)을 불러옵니다. 20강 가상 기체의 81~84와 구별하세요.
source ../../tools/waffle_env.bash "$1"
# 호기별 임시 YAML을 만듭니다. trap은 이 셸이 끝날 때 임시 파일을 정리합니다.
params=$(mktemp --suffix=.yaml)
trap 'rm -f "$params"' EXIT
# 아래 파이썬 코드가 sys.argv[1]로 임시 파일 경로를 받습니다.
python3 - "$params" <<'PY'
from pathlib import Path
import os
import sys
import yaml

# 실기체용 센서와 AMCL, 속도 평활기, 충돌 감시 설정을 바탕으로 필요한 항목만 조합합니다.
base = Path('../../turtlebot3_manipulation_bringup/config/nav2.yaml')
cfg = yaml.safe_load(base.read_text())
arena = yaml.safe_load(Path('arena/nav2.yaml').read_text())
# Retain hardware AMCL, robot footprint, physical laser, velocity smoother
# and collision monitor. Use the arena controller for short corner segments.
amcl = cfg['amcl']['ros__parameters']
home = Path(os.environ.get('ROS_HOME', Path.home()/'.ros'))
# AMCL의 위치 저장 경로를 기체별로 분리합니다. 시작 후 같은 도메인의 RViz에서 해당 기체만 초기화합니다.
amcl['saved_pose_filepath'] = str(home / (os.environ['WAFFLE_NAME'] + '_amcl_pose.yaml'))
amcl['initialize_at_saved_pose'] = False
amcl['set_initial_pose'] = False
# 경기장의 controller_server 전체를 복사합니다. 시뮬레이션 튜닝 값은 실기에 연결하기 전에 복구하세요.
cfg['controller_server'] = arena['controller_server']
ctrl = cfg['controller_server']['ros__parameters']
# 실물 전용으로 직진 상한(m/s), 회전 속도(rad/s), 위치 허용 오차(m)를 다시 지정합니다.
ctrl['FollowPath']['max_linear_vel'] = .12
ctrl['FollowPath']['rotate_to_heading_angular_vel'] = .50
ctrl['general_goal_checker']['xy_goal_tolerance'] = .045
cfg['planner_server']['ros__parameters']['GridBased']['tolerance'] = .025
cfg['bt_navigator']['ros__parameters']['default_nav_to_pose_bt_xml'] = str(Path('arena/navigate.xml').resolve())
# 속도 평활기의 각 배열은 [앞뒤 m/s, 좌우 m/s, 회전 rad/s] 순서입니다.
smooth = cfg['velocity_smoother']['ros__parameters']
smooth.update(max_velocity=[.12, 0., .55], min_velocity=[0., 0., -.55])
# safe_dump로 조립한 설정을 임시 파일에 저장합니다. 원본 YAML은 유지됩니다.
Path(sys.argv[1]).write_text(yaml.safe_dump(cfg, sort_keys=False))
print('Nav2', os.environ['WAFFLE_NAME'], 'domain', os.environ['ROS_DOMAIN_ID'],
      'map', Path('arena/arena_1216_final.yaml').resolve(), flush=True)
PY
# 두 번째 인자가 --check이면 여기서 종료합니다. 이 검사는 실제 기체 연결이나 위치를 확인하지 않습니다.
if [[ "${2:-}" == --check ]]; then
    echo '설정 생성 완료. Nav2 실행과 주행 명령 없음.'
    exit 0
fi
# 이 명령을 실행한 컴퓨터에서 Nav2가 동작합니다. map:= 과 params_file:= 은 launch 인자입니다.
ros2 launch nav2_bringup bringup_launch.py map:="$PWD/arena/arena_1216_final.yaml" \
    params_file:="$params" use_composition:=False use_sim_time:=False \
    use_keepout_zones:=False use_speed_zones:=False
