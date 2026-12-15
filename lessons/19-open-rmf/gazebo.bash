#!/usr/bin/env bash
# Start the simulated classroom from any working directory. This never uses Nav2.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source /opt/ros/lyrical/setup.bash
local_rmf="${XDG_CACHE_HOME:-$HOME/.cache}/waffle-mpx/lesson19/opt/ros/lyrical"
if ! ros2 pkg prefix rmf_fleet_adapter_python >/dev/null 2>&1 && [[ -d "$local_rmf" ]]; then
  arch="$(dpkg-architecture -qDEB_HOST_MULTIARCH)"
  python_version="$(/usr/bin/python3 -c 'import sys; print("python%d.%d" % sys.version_info[:2])')"
  export AMENT_PREFIX_PATH="$local_rmf:$AMENT_PREFIX_PATH"
  export LD_LIBRARY_PATH="$local_rmf/lib:$local_rmf/lib/$arch:$local_rmf/lib/rmf_fleet_adapter:$LD_LIBRARY_PATH"
  export PYTHONPATH="$local_rmf/lib/python/site-packages:$local_rmf/lib/$python_version/site-packages:$PYTHONPATH"
fi
if ! ros2 pkg prefix rmf_fleet_adapter_python >/dev/null 2>&1 || ! command -v gz >/dev/null; then
  echo 'README.md의 설치 절차에 따라 Lyrical용 Open-RMF와 Gazebo를 설치하세요.' >&2
  exit 1
fi
echo 'READY gazebo 표시 후 http://localhost:3019/ 에서 교차 주행 시작을 누르세요.'
exec /usr/bin/python3 demo.py --robots "${1:-4}" --gazebo --web
