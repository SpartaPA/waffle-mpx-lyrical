#!/usr/bin/env bash
# One physical robot domain per invocation. No goal or initial pose is sent.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [[ $# -lt 1 || $# -gt 2 || ! "$1" =~ ^waffle[1-4]$ || ( $# == 2 && "$2" != "--check" ) ]]; then
  echo '사용법: bash real_nav2.bash waffle1 [--check]' >&2
  exit 2
fi
source ../../tools/waffle_env.bash "$1"
params=$(mktemp --suffix=.yaml)
trap 'rm -f "$params"' EXIT
python3 - "$params" <<'PY'
from pathlib import Path
import os
import sys
import yaml

base = Path('../../turtlebot3_manipulation_bringup/config/nav2.yaml')
cfg = yaml.safe_load(base.read_text())
arena = yaml.safe_load(Path('arena/nav2.yaml').read_text())
# Retain hardware AMCL, robot footprint, physical laser, velocity smoother
# and collision monitor. Use the arena controller for short corner segments.
amcl = cfg['amcl']['ros__parameters']
home = Path(os.environ.get('ROS_HOME', Path.home()/'.ros'))
amcl['saved_pose_filepath'] = str(home / (os.environ['WAFFLE_NAME'] + '_amcl_pose.yaml'))
amcl['initialize_at_saved_pose'] = False
amcl['set_initial_pose'] = False
cfg['controller_server'] = arena['controller_server']
ctrl = cfg['controller_server']['ros__parameters']
ctrl['FollowPath']['max_linear_vel'] = .12
ctrl['FollowPath']['rotate_to_heading_angular_vel'] = .50
ctrl['general_goal_checker']['xy_goal_tolerance'] = .045
cfg['planner_server']['ros__parameters']['GridBased']['tolerance'] = .025
cfg['bt_navigator']['ros__parameters']['default_nav_to_pose_bt_xml'] = str(Path('arena/navigate.xml').resolve())
smooth = cfg['velocity_smoother']['ros__parameters']
smooth.update(max_velocity=[.12, 0., .55], min_velocity=[0., 0., -.55])
Path(sys.argv[1]).write_text(yaml.safe_dump(cfg, sort_keys=False))
print('Nav2', os.environ['WAFFLE_NAME'], 'domain', os.environ['ROS_DOMAIN_ID'],
      'map', Path('arena/arena_1216_final.yaml').resolve(), flush=True)
PY
if [[ "${2:-}" == --check ]]; then
    echo '설정 생성 완료. Nav2 실행과 주행 명령 없음.'
    exit 0
fi
ros2 launch nav2_bringup bringup_launch.py map:="$PWD/arena/arena_1216_final.yaml" \
    params_file:="$params" use_composition:=False use_sim_time:=False \
    use_keepout_zones:=False use_speed_zones:=False
