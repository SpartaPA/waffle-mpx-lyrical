# 20강 · 터틀봇 4대의 작업 배정

**[터미널별 실습 순서표](PRACTICE.md)**에서 환경 설정, Python 코드 수정, Gazebo 주행, 기록 비교, 종료 순서로 진행하세요.

[Python 과제](../physical-ai/guides/20.md) · [실물 터틀봇 연결](HARDWARE.md) · [실습지 2쪽](../physical-ai/worksheets.pdf#page=2)

![출발점 H1~H4와 목적지 G1~G4](images/arena.png)

## 실행 전 확인

- 가상 로봇 네 대는 한 노트북에서 실행합니다. [설치](../19-open-rmf/INSTALL.md) 후 `bash check_setup.bash`를 실행하세요.
- `lessons/20-task-allocation`에서 `bash gazebo.bash`로 시작합니다. 숫자 인자는 관제 도메인입니다. 대수는 네 대로 고정합니다.
- `READY gazebo waffle1 waffle2 waffle3 waffle4`가 보이면 [한국어 관제](http://localhost:3019/)를 여세요. [로봇](http://localhost:3000/robots)과 [작업 상태](http://localhost:3000/tasks)를 확인할 수 있습니다.
- [Nav2 검사](check_nav2.py)에서 81~84번 모두 `active`이고 도메인별 `/navigate_to_pose` 서버가 한 개씩인지 확인하세요. 한 대라도 준비되지 않으면 주행 요청을 보내지 마세요.
- 지정 배정과 자동 배정 사이에는 시뮬레이터를 종료하고 다시 켭니다. 두 회차의 `LOG` 폴더를 각각 기록하세요.

## 저장된 주행 영상과 로그

[시계 방향 지정 배정 영상](media/cross.mp4) · [자동 배정 영상](media/auto.mp4)

영상은 이 경기장에서 녹화한 Gazebo 화면입니다. GitHub에서 미리보기가 열리지 않으면 저장소의 `media` 폴더에서 MP4를 재생하세요. Python만 있는 PC에서는 다음 명령으로 같은 수치를 검산합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
python3 compare.py example/cross example/auto
```

[2D 재생용 패키지](../19-open-rmf/INSTALL.md#6-기록-재생) 설치 후에는 녹화한 주행 경로를 3배속으로 볼 수 있습니다. 첫 창을 닫으면 다음 창이 열립니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
python3 view.py --replay ../20-task-allocation/example/cross --speed 3
python3 view.py --replay ../20-task-allocation/example/auto --speed 3
```

### 월드만 확인하기

[지도 원본](arena/arena_1216_final.yaml)과 [점유 격자](arena/arena_1216_final.pgm)에서 벽의 충돌 형상을 만들고 [경로 그래프](arena/graph.yaml)를 바닥에 그립니다. 정적 배치를 보고 싶을 때만 다음 명령을 사용합니다. `bash gazebo.bash`를 사용하면 월드는 자동으로 생성됩니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
source ../19-open-rmf/env.bash
WORLD=$(mktemp -d)
python3 export_world.py "$WORLD"
gz sim -r --gui-config "$PWD/arena/arena.gui" "$WORLD/arena_1216_final.sdf"
```

## 종료와 문제 해결

| 증상 | 확인 방법 |
|---|---|
| 19강 창고가 보임 | 이전 실행기를 Ctrl+C로 종료합니다. `pwd`가 `lessons/20-task-allocation`으로 끝나는 A에서 `bash gazebo.bash`를 실행합니다. |
| 웹이 이미 실행 중임 | [한국어 관제](http://localhost:3019/)가 정상이라면 기존 실행기를 사용합니다. 모든 실행기를 종료한 뒤에도 본인 실습의 컨테이너만 남았을 때 아래 명령으로 상태를 확인합니다. |
| 네 대 중 한 대가 움직이지 않음 | `check_nav2.py`로 활성 상태를 확인하고 Tasks에서 해당 로봇에 배정된 일이 있는지 봅니다. |
| 모서리에서 대기하거나 다시 회전함 | `nav2.csv`의 위치와 yaw, 상태를 함께 읽습니다. 같은 위치라도 다음 진행 방향이 다르면 회전이 필요합니다. 반복 취소·후진·과도한 접근이 보이면 중단하고 상태 기록을 확인하세요. |
| `FLEET STOP` 또는 위치·지도 오류 | 추가 요청을 보내지 말고 로그의 도메인, TF, 지도 일치 여부를 확인하세요. 다른 Nav2나 관제 실행기가 중복됐는지 봅니다. |
| 8/8 또는 비교 불가 | 복귀나 중복 요청이 들어간 회차를 분리하세요. 같은 초기 위치에서 각 명령을 한 번씩 실행합니다. |

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml ps --all
```

본인이 실행한 `waffle-lesson19` 컨테이너만 남은 경우에 한해 위 명령의 `ps --all`을 `down`으로 바꾸어 종료합니다. 정상 종료는 A에서 Ctrl+C 한 번이면 됩니다.
