#!/usr/bin/env bash
# Start the simulated classroom from any working directory. This never uses Nav2.
# 여기는 19강 기본 월드입니다. 예를 들어 bash gazebo.bash 2는 두 대로 시작합니다.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./env.bash
if ! ros2 pkg prefix rmf_fleet_adapter_python >/dev/null 2>&1 || ! command -v gz >/dev/null; then
  echo 'INSTALL.md의 설치 절차에 따라 Lyrical용 Open-RMF와 Gazebo를 설치하세요.' >&2
  exit 1
fi
echo 'READY gazebo 표시 후 http://localhost:3019/ 에서 교차 주행 시작을 누르세요.'
# 첫 인자는 로봇 대수입니다. 경기장과 로봇별 Nav2가 필요하면 ../20-task-allocation/gazebo.bash를 쓰세요.
exec /usr/bin/python3 demo.py --robots "${1:-4}" --gazebo --web
