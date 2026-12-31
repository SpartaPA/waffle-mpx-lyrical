# Source in a physical robot, Nav2 or RMF terminal. No processes are launched.
# 실물 환경에서 저장소 루트 기준으로 source tools/waffle_env.bash waffle1을 사용합니다.
# Pi와 그 기체의 Nav2·RViz 터미널은 같은 이름을 씁니다. 별도 관제 터미널에서는 마지막 인자를 rmf로 바꿉니다.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo 'Use source tools/waffle_env.bash waffle1 (or waffle2, waffle3, waffle4, rmf)' >&2
  exit 2
fi

_waffle_load_identity() {
  # 첫 인자가 없으면 기존 WAFFLE_NAME을 사용합니다. local 변수는 이 함수가 끝나면 사라집니다.
  local name="${1-${WAFFLE_NAME:-}}" repo domain
  if (( $# > 1 )) || [[ ! "$name" =~ ^(waffle[1-4]|rmf)$ ]]; then
    echo '지정 가능한 이름은 waffle1, waffle2, waffle3, waffle4, rmf입니다.' >&2
    return 2
  fi
  if [[ -n "${ROS_DISTRO:-}" && "$ROS_DISTRO" != lyrical ]]; then
    echo '다른 ROS 환경을 해제하고 새 Bash 터미널을 여세요.' >&2
    return 1
  fi
  # Pi와 노트북의 새 터미널마다 같은 팀 번호를 지정합니다. 미지정 시 기존 1팀 번호 사용.
  export WAFFLE_TEAM="${WAFFLE_TEAM-1}"
  if [[ ! "$WAFFLE_TEAM" =~ ^[1-6]$ ]]; then
    echo 'WAFFLE_TEAM은 1~6 중 하나를 지정하세요.' >&2
    return 2
  fi
  # 이 파일의 위치에서 저장소 경로를 구하므로 다른 폴더에서도 source로 불러올 수 있습니다.
  repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || return 1
  source "$repo/tools/lyrical_env.bash" || return 1
  if [[ "$name" == rmf ]]; then
    source "$repo/lessons/19-open-rmf/env.bash" || return 1
  fi
  # $(...)는 출력값을 변수에 넣습니다. 이름과 도메인의 대응은 설치된 waffle_identity.py에서 가져옵니다.
  domain=$(/usr/bin/python3 -c '
import sys
from waffle_identity import team_domains
import os
RMF_DOMAIN, DOMAINS = team_domains(os.environ["WAFFLE_TEAM"])
print(RMF_DOMAIN if sys.argv[1] == "rmf" else DOMAINS[sys.argv[1]])' "$name") || {
    echo 'turtlebot3_manipulation_bringup을 다시 빌드한 뒤 환경을 불러오세요.' >&2
    return 1
  }
  # rmf는 관제 전용입니다. 앞서 기체를 선택한 적이 있어도 WAFFLE_NAME을 제거합니다.
  if [[ "$name" == rmf ]]; then
    unset WAFFLE_NAME
  else
    export WAFFLE_NAME="$name"
  fi
  # 실물은 다른 컴퓨터의 ROS 노드를 찾아야 하므로 가상 실습의 로컬 탐색 제한을 해제합니다.
  unset ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE
  export ROS_DOMAIN_ID="$domain" RMW_IMPLEMENTATION=rmw_fastrtps_cpp
  # 실기체 셸에만 적용합니다. 기존 Fast DDS 설정과 시스템 전체의 소켓 기본값은 유지합니다.
  if [[ -z "${FASTDDS_DEFAULT_PROFILES_FILE:-}" && -z "${FASTRTPS_DEFAULT_PROFILES_FILE:-}" &&
        ! -f DEFAULT_FASTDDS_PROFILES.xml && ! -f DEFAULT_FASTRTPS_PROFILES.xml ]]; then
    export FASTDDS_DEFAULT_PROFILES_FILE="$repo/tools/waffle_fastdds.xml"
  fi
  printf '[Waffle] %s  ROS_DOMAIN_ID=%s  RMW_IMPLEMENTATION=%s\n' "$name" "$domain" "$RMW_IMPLEMENTATION"
}

# "$@"는 받은 인자를 각각 유지한 채 함수에 전달합니다. 끝에서 임시 함수만 지웁니다.
if _waffle_load_identity "$@"; then
  unset -f _waffle_load_identity
else
  unset -f _waffle_load_identity
  return 1
fi
