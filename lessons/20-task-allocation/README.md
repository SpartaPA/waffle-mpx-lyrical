# 20강 · 터틀봇 4대의 작업 배정과 비용 함수

[Python 과제](../physical-ai/guides/20.md) · [실기체 연결](HARDWARE.md) · [실습지 2쪽](../physical-ai/worksheets.pdf#page=2)

동일한 출발점에서 지정 배정과 자동 배정을 한 번씩 실행합니다.

![20강 가제보 경기장의 시작 배치](images/arena.png)

지도 왼쪽 위부터 H1·H2, 아래에는 H3·H4가 있습니다. H는 출발점, G는 목적지입니다. 화살표는 시계 방향 진행을 뜻합니다. 공용 통로는 위쪽 **C**, 오른쪽 **E**, 아래쪽 **D**, 왼쪽 **W**입니다. 노란 배경은 RMF가 사용 순서를 조정하는 구간입니다. 출발점과 목적지로 드나드는 흰색 가지 길은 양방향입니다.

## 1. 저장소 받기

처음 받는 팀은 Ubuntu 노트북의 Bash에서 아래 명령을 한 번 실행합니다. Gazebo가 저장소 안의 로봇 메시를 사용하므로 전체를 받습니다.

```bash
sudo apt update
sudo apt install git
mkdir -p ~/waffle_mpx
git clone --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle_mpx/src
```

이미 받은 팀은 기존 작업을 보존한 뒤 아래 명령으로 업데이트하세요. 다른 위치에 받았다면 이 문서의 `~/waffle_mpx/src`를 해당 저장소 루트로 바꿉니다.

```bash
cd ~/waffle_mpx/src
git status --short --branch
git fetch origin
git switch feature/lesson19-open-rmf && git pull --ff-only origin feature/lesson19-open-rmf
```

## 2. 실습 전 설치

1. [Ubuntu 버전에 맞는 ROS 2 Lyrical](../19-open-rmf/INSTALL.md#2-ros-2-lyrical) → [Open-RMF](../19-open-rmf/INSTALL.md#3-open-rmf) → [Gazebo Jetty](../19-open-rmf/INSTALL.md#4-gazebo-jetty) → [Docker Compose와 웹](../19-open-rmf/INSTALL.md#5-docker와-웹)을 준비합니다.
2. 19강 환경이 준비된 PC도 **Nav2**를 추가하고 20강 점검을 실행합니다. 그래픽 데스크톱에서 진행합니다.

```bash
sudo apt update
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup python3-numpy python3-pil python3-yaml
cd ~/waffle_mpx/src/lessons/20-task-allocation
ROS_DOMAIN_ID=19 docker compose -f ../19-open-rmf/web/compose.yaml pull
bash check_setup.bash
```

마지막에 `[20강] 지도, 경로, Nav2 구성 확인 완료`가 나와야 합니다. 실물 Pi와 모터는 시뮬레이션에 연결하지 않습니다. 실습 PC에서 실행할 수 없을 때는 [저장된 영상과 기록](#7-시연-영상과-기록-재생)을 사용합니다.

## 3. 터미널 A에서 시뮬레이션 켜기

```bash
cd ~/waffle_mpx/src/lessons/20-task-allocation
bash gazebo.bash
```

이 폴더의 실행기가 가제보, 지도, **독립 Nav2 네 세트**, RMF Core, Fleet Adapter, 한국어 웹과 공식 관제 화면을 함께 시작합니다. **19강 폴더에서 실행하는 `bash gazebo.bash 4`는 기존 19강용입니다.** 20강 실행기의 숫자 인자는 관제 도메인입니다. 대수는 네 대로 고정합니다.

```text
READY gazebo waffle1 waffle2 waffle3 waffle4
```

위 문구를 기다린 뒤 [한국어 관제 화면](http://localhost:3019/)을 여세요. 20강 경기장, 네 출발점, 완료 0/0을 확인합니다. A는 켜 둡니다. [공식 Robots](http://localhost:3000/robots)의 Mutex Groups에서 공용 구간의 점유자를 확인할 수 있습니다. [Tasks](http://localhost:3000/tasks)에서는 작업 상태와 로봇을 읽습니다.

| 구성 | 도메인 | 하는 일 |
|---|---|---|
| 관제 | 기본 19 | Open-RMF가 작업을 접수하고 담당 플릿과 통로 사용 순서를 정합니다. |
| waffle1, 2, 3, 4 | 각각 81, 82, 83, 84 | 도메인마다 `map_server`, `planner_server`, `controller_server`, `bt_navigator`와 수명 주기 관리자가 따로 실행됩니다. |

**6개 팀**이 별도 노트북에서 진행하면 관제 도메인을 1~6팀 순서대로 61~66으로 정할 수 있습니다. 1팀은 A에서 `bash gazebo.bash 61`을 실행하고 B와 C의 `ROS_DOMAIN_ID=19`를 `61`로 바꾸세요. 두 회차 모두 같은 번호를 사용합니다. 네 가상 로봇의 도메인은 노트북 안에서만 탐색하도록 설정합니다. 각 PC에서 실행기는 하나만 켭니다.

## 4. 터미널 B에서 작업 보내기

같은 노트북에서 새 터미널을 엽니다. 공통 요청 프로그램과 로그는 19강 폴더에 있습니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=19 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
python3 ../20-task-allocation/check_nav2.py
```

81~84마다 `active`와 `/navigate_to_pose 1개`가 나오는지 확인합니다. [확인 프로그램](check_nav2.py)은 상태만 조회합니다. **로봇 한 대라도 준비되지 않았으면 작업 전송 전에 원인을 확인하세요.**

### 1회차 지정 배정

```bash
python3 task.py cross 4
```

또는 웹에서 **지정 배정**을 한 번 누릅니다. 두 가지 중 하나만 사용합니다. 1호기가 G1, 2호기가 G2, 3호기가 G3, 4호기가 G4를 맡습니다. 1호기는 H1에서 출발해 **C → E → D**를 지나 G1에 도착합니다. 벽을 관통하는 직선거리로 계산한 예상 시간과 달라지는 이유를 찾아보세요.

![지정 배정을 진행하는 네 대의 위치와 공용 구간](images/cross.png)

`queued`는 접수 상태입니다. 웹에 **4/4**가 뜨면 B에서 아래 명령을 실행하고 출력 첫 줄에 나오는 폴더를 적습니다.

```bash
python3 report.py
```

**A에서 Ctrl+C를 한 번** 누르고 종료 문구와 셸 입력 줄을 기다립니다. 복귀 버튼을 누르면 같은 기록에 복귀 네 건이 추가되므로 두 회차 비교에는 쓰지 않습니다.

### 2회차 자동 배정

A에서 `bash gazebo.bash`를 다시 실행합니다. 팀별 번호를 썼다면 동일한 인자를 붙입니다. `READY` 뒤에 웹을 새로 고치고 초기 위치와 완료 0/0을 확인합니다. B에서 다음 명령을 한 번 실행하거나 웹에서 **자동 배정**을 누릅니다.

```bash
python3 task.py workload
```

G1~G4를 각각 한 건씩 요청합니다. 담당자는 지정하지 않습니다. 한 대가 두 건을 맡을 수도 있습니다. 완료 **4/4** 후 B에서 `python3 report.py`로 두 번째 폴더를 기록하고 A에서 **Ctrl+C**로 종료합니다.

![자동 배정 완료 후 목적지와 담당 로봇](images/auto.png)

## 5. 터미널 C에서 로봇별 Nav2 확인하기

A가 켜진 동안 선택한 로봇을 관찰합니다. 아래 예시는 1호기입니다. 마지막 줄은 다음 작업이 진행되는 동안 실행해 결과를 보고 C에서 Ctrl+C로 종료합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=81
ros2 lifecycle get /bt_navigator --spin-time 2
ros2 lifecycle get /controller_server --spin-time 2
ros2 action info /navigate_to_pose
ros2 topic echo /navigate_to_pose/_action/status action_msgs/msg/GoalStatusArray --no-daemon
```

다른 로봇은 82, 83, 84를 사용합니다. `ros2 action info`가 탐색 직후 0개로 보이면 잠시 뒤 다시 확인하세요. 1호기에서는 `/waffle1_rmf_bridge`와 `/bt_navigator`를 찾습니다. RMF 관제 쪽을 보려면 새 터미널에서 4절의 환경 설정을 한 뒤 다음 명령을 실행하세요.

```bash
ros2 topic list --no-daemon --spin-time 2
ros2 topic echo --no-daemon --spin-time 2 /fleet_states rmf_fleet_msgs/msg/FleetState --once --field robots
```

**제어 흐름**은 `task.py → RMF → 로봇별 NavigateToPose → 경로 계획 → 주행 제어 → /cmd_vel → Gazebo 구동륜`입니다. 가제보의 위치로 TF와 오도메트리를 구성합니다. 2D 스캔은 지도 벽과 가제보에 있는 다른 차체 위치를 바탕으로 계산합니다. 시뮬레이션에서는 AMCL 초기 위치를 찍지 않습니다. [실기체](HARDWARE.md)에서는 실제 라이다와 AMCL을 사용합니다.

## 6. 기록과 비용 비교

[Python 과제](../physical-ai/guides/20.md)에서 고친 `solve()`로 G1의 담당자를 예측합니다. 이 명령은 벽과 통행 방향을 반영한 그래프 거리를 읽어서 이동 시간으로 환산합니다. 네트워크에 작업을 전송하지 않습니다.

```bash
cd ~/waffle_mpx/src/lessons/20-task-allocation
python3 arena_cost.py goal1
python3 arena_cost.py goal1 --wait 0 0 0 30
```

기본 속도는 계산용 0.20 m/s입니다. 대기 시간을 바꿔 예측한 결과와 실제 RMF의 배정 결과를 구분하세요. 이 계산은 첫 작업 한 건만 고려하고 방향 전환과 이미 수락한 작업을 생략합니다.

B에서 다음을 실행합니다. 최근 20강 Gazebo 기록 두 개를 시간순으로 읽습니다. 다른 실행이 섞였다면 두 번째 명령 형식으로 `LOG` 경로를 직접 지정하세요.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
python3 ../20-task-allocation/compare.py
```

```bash
read -r -p "지정 배정 LOG 폴더 > " CROSS
read -r -p "자동 배정 LOG 폴더 > " AUTO
python3 ../20-task-allocation/compare.py "$CROSS" "$AUTO"
```

두 실행의 담당자, 이동 거리와 대기 시간을 표로 정리합니다.

## 7. 시연 영상과 기록 재생

[시계 방향 지정 배정 영상](media/cross.mp4) · [자동 배정 영상](media/auto.mp4)

영상은 이 경기장에서 녹화한 Gazebo 화면입니다. GitHub에서 미리보기가 열리지 않으면 저장소의 `media` 폴더에서 MP4를 재생하세요. Python만 있는 PC에서는 다음 명령으로 같은 수치를 검산합니다.

```bash
cd ~/waffle_mpx/src/lessons/20-task-allocation
python3 compare.py example/cross example/auto
```

[2D 재생용 패키지](../19-open-rmf/INSTALL.md#6-기록-재생) 설치 후에는 녹화한 주행 경로를 3배속으로 볼 수 있습니다. 첫 창을 닫으면 다음 창이 열립니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
python3 view.py --replay ../20-task-allocation/example/cross --speed 3
python3 view.py --replay ../20-task-allocation/example/auto --speed 3
```

### 월드만 확인하기

[지도 원본](arena/arena_1216_final.yaml)과 [점유 격자](arena/arena_1216_final.pgm)에서 벽의 충돌 형상을 만들고 [경로 그래프](arena/graph.yaml)를 바닥에 그립니다. 정적 배치를 보고 싶을 때만 다음 명령을 사용합니다. **실습 중에는 3절에서 이 월드를 자동으로 생성합니다.**

```bash
cd ~/waffle_mpx/src/lessons/20-task-allocation
source ../19-open-rmf/env.bash
WORLD=$(mktemp -d)
python3 export_world.py "$WORLD"
gz sim -r --gui-config "$PWD/arena/arena.gui" "$WORLD/arena_1216_final.sdf"
```

## 8. 종료와 문제 해결

| 증상 | 확인 방법 |
|---|---|
| 19강 창고가 보임 | 이전 실행기를 Ctrl+C로 종료합니다. `pwd`가 `lessons/20-task-allocation`으로 끝나는 A에서 `bash gazebo.bash`를 실행합니다. |
| 웹이 이미 실행 중임 | [한국어 관제](http://localhost:3019/)가 정상이라면 기존 실행기를 사용합니다. 모든 실행기를 종료한 뒤에도 본인 실습의 컨테이너만 남았을 때 아래 명령으로 상태를 확인합니다. |
| 네 대 중 한 대가 움직이지 않음 | `check_nav2.py`로 활성 상태를 확인하고 Tasks에서 해당 로봇에 배정된 일이 있는지 봅니다. |
| 모서리에서 대기하거나 다시 회전함 | `nav2.csv`의 위치와 yaw, 상태를 함께 읽습니다. 같은 위치라도 다음 진행 방향이 다르면 회전이 필요합니다. 반복 취소·후진·과도한 접근이 보이면 중단하고 상태 기록을 확인하세요. |
| `FLEET STOP` 또는 위치·지도 오류 | 추가 요청을 보내지 말고 로그의 도메인, TF, 지도 일치 여부를 확인하세요. 다른 Nav2나 관제 실행기가 중복됐는지 봅니다. |
| 8/8 또는 비교 불가 | 복귀나 중복 요청이 들어간 회차를 분리하세요. 같은 초기 위치에서 각 명령을 한 번씩 실행합니다. |

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml ps --all
```

본인이 실행한 `waffle-lesson19` 컨테이너만 남은 경우에 한해 위 명령의 `ps --all`을 `down`으로 바꾸어 종료합니다. 정상 종료는 A에서 Ctrl+C 한 번이면 됩니다.
