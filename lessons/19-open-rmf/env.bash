# Source in the lesson terminal. Keep an existing Lyrical workspace overlay.
if [[ ! -f /opt/ros/lyrical/setup.bash ]]; then
  echo 'ROS 2 Lyrical을 찾지 못했습니다. INSTALL.md의 ROS 설치 절차를 확인하세요.' >&2
  return 1
fi
if [[ -n "${ROS_DISTRO:-}" && "$ROS_DISTRO" != lyrical ]]; then
  echo "현재 ROS 배포판은 $ROS_DISTRO 입니다. 다른 ROS 환경을 불러오지 않은 터미널을 사용하세요." >&2
  return 1
fi
if [[ -z "${ROS_DISTRO:-}" ]] || ! command -v ros2 >/dev/null; then
  source /opt/ros/lyrical/setup.bash || return 1
fi

# Some teaching PCs have a user-local copy of the matching binary packages.
_rmf19="${XDG_CACHE_HOME:-$HOME/.cache}/waffle-mpx/lesson19/opt/ros/lyrical"
if [[ -d "$_rmf19" ]] && ! ros2 pkg prefix rmf_fleet_adapter_python >/dev/null 2>&1; then
  _rmf19_arch="$(/usr/bin/python3 -c 'import sysconfig; print(sysconfig.get_config_var("MULTIARCH"))')"
  _rmf19_py="$(/usr/bin/python3 -c 'import sys; print("python%d.%d" % sys.version_info[:2])')"
  export AMENT_PREFIX_PATH="$_rmf19${AMENT_PREFIX_PATH:+:$AMENT_PREFIX_PATH}"
  export LD_LIBRARY_PATH="$_rmf19/lib:$_rmf19/lib/$_rmf19_arch:$_rmf19/lib/rmf_fleet_adapter${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  export PYTHONPATH="$_rmf19/lib/python/site-packages:$_rmf19/lib/$_rmf19_py/site-packages${PYTHONPATH:+:$PYTHONPATH}"
fi
unset _rmf19 _rmf19_arch _rmf19_py
