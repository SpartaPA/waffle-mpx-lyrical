#!/usr/bin/env bash
# One laptop, Gazebo only. No hardware client is started.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../19-open-rmf"
source ./env.bash
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
exec /usr/bin/python3 demo.py --robots 4 --arena --gazebo --web --domain "${1:-19}"
