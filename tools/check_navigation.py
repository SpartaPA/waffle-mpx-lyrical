"""설치된 파라미터 파일을 확인합니다. 하드웨어나 Nav2 노드는 시작하지 않습니다."""
import ctypes
import ctypes.util
from pathlib import Path
import sys

import yaml


def check_nav(path):
    cfg = yaml.safe_load(path.read_text())
    for key in ('amcl', 'planner_server', 'controller_server', 'bt_navigator',
                'velocity_smoother', 'collision_monitor'):
        if not cfg.get(key, {}).get('ros__parameters'):
            raise ValueError(f'{path}  {key} 누락')
    outlines = []
    for kind in ('local_costmap', 'global_costmap'):
        polygon = yaml.safe_load(cfg[kind][kind]['ros__parameters']['footprint'])
        if len(polygon) < 3 or any(len(point) != 2 for point in polygon):
            raise ValueError(f'{kind} 차체 외곽선을 확인하세요.')
        outlines.append(polygon)
    if outlines[0] != outlines[1]:
        raise ValueError('두 costmap의 차체 외곽선이 서로 다릅니다.')
    follow = cfg['controller_server']['ros__parameters']['FollowPath']
    if 'MPPI' in follow['plugin']:
        for key in ('CostCritic', 'TrajectoryValidator'):
            if follow[key].get('consider_footprint') is not True:
                raise ValueError(f'{key}의 consider_footprint 설정을 확인하세요.')


def check_lua(path):
    # loadfile은 문법만 검사하며 학생이 수정한 Lua 코드를 실행하지 않습니다.
    lib = ctypes.CDLL(ctypes.util.find_library('lua5.2') or 'liblua5.2.so.0')
    ptr = ctypes.c_void_p
    lib.luaL_newstate.restype = ptr
    lib.luaL_loadfilex.argtypes = [ptr, ctypes.c_char_p, ctypes.c_char_p]
    lib.lua_tolstring.argtypes = [ptr, ctypes.c_int, ptr]
    lib.lua_tolstring.restype = ctypes.c_char_p
    lib.lua_close.argtypes = [ptr]
    state = lib.luaL_newstate()
    if not state:
        raise MemoryError('Lua')
    try:
        if lib.luaL_loadfilex(state, bytes(path), None):
            raise ValueError(lib.lua_tolstring(state, -1, None).decode())
    finally:
        lib.lua_close(state)


if __name__ == '__main__':
    from ament_index_python.packages import get_package_share_directory as share
    try:
        check_nav(Path(share('turtlebot3_manipulation_bringup')) / 'config/nav2.yaml')
        folder = Path(share('turtlebot3_manipulation_cartographer')) / 'config'
        check_lua(folder / 'turtlebot3_2d.lua')
        if not (folder / 'map_builder.lua').is_file():
            raise ValueError('map_builder.lua 누락')
    except (ValueError, KeyError, TypeError, AttributeError, OSError, yaml.YAMLError) as error:
        sys.exit(f'설정 검사 실패  {error}')
