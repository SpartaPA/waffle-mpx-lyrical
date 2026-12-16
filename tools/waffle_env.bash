# Source in a physical robot, Nav2 or RMF terminal. No processes are launched.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo 'Use source tools/waffle_env.bash waffle1 (or waffle2, waffle3, waffle4, rmf)' >&2
  exit 2
fi

_waffle_load_identity() {
  local name="${1-${WAFFLE_NAME:-}}" repo domain
  if (( $# > 1 )) || [[ ! "$name" =~ ^(waffle[1-4]|rmf)$ ]]; then
    echo '지정 가능한 이름은 waffle1, waffle2, waffle3, waffle4, rmf입니다.' >&2
    return 2
  fi
  if [[ -n "${ROS_DISTRO:-}" && "$ROS_DISTRO" != lyrical ]]; then
    echo '다른 ROS 환경을 해제하고 새 Bash 터미널을 여세요.' >&2
    return 1
  fi
  repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || return 1
  source "$repo/tools/lyrical_env.bash" || return 1
  if [[ "$name" == rmf ]]; then
    source "$repo/lessons/19-open-rmf/env.bash" || return 1
  fi
  domain=$(/usr/bin/python3 -c '
import sys
from waffle_identity import DOMAINS, RMF_DOMAIN
print(RMF_DOMAIN if sys.argv[1] == "rmf" else DOMAINS[sys.argv[1]])' "$name") || {
    echo 'turtlebot3_manipulation_bringup을 다시 빌드한 뒤 환경을 불러오세요.' >&2
    return 1
  }
  if [[ "$name" == rmf ]]; then
    unset WAFFLE_NAME
  else
    export WAFFLE_NAME="$name"
  fi
  unset ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE
  export ROS_DOMAIN_ID="$domain" RMW_IMPLEMENTATION=rmw_fastrtps_cpp
  printf '[Waffle] %s  ROS_DOMAIN_ID=%s  RMW_IMPLEMENTATION=%s\n' "$name" "$domain" "$RMW_IMPLEMENTATION"
}

if _waffle_load_identity "$@"; then
  unset -f _waffle_load_identity
else
  unset -f _waffle_load_identity
  return 1
fi
