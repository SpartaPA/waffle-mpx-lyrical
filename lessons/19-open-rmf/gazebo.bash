#!/usr/bin/env bash
# Start the simulated classroom from any working directory. This never uses Nav2.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source ./env.bash
if ! ros2 pkg prefix rmf_fleet_adapter_python >/dev/null 2>&1 || ! command -v gz >/dev/null; then
  echo 'INSTALL.md의 설치 절차에 따라 Lyrical용 Open-RMF와 Gazebo를 설치하세요.' >&2
  exit 1
fi
echo 'READY gazebo 표시 후 http://localhost:3019/ 에서 교차 주행 시작을 누르세요.'
exec /usr/bin/python3 demo.py --robots "${1:-4}" --gazebo --web
