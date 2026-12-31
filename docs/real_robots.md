# Waffle Pi 실기체 3대와 관제 노트북 설치·실행

**한 대씩 연결을 확인한 뒤 세 대를 함께 조회한다.** 아래 예시는 1팀, 기체 이름은 `waffle1`, `waffle2`, `waffle3`. 4대 실습에서는 `waffle4`까지 추가한다.

| 장치 | 터미널 | 실행 내용 |
|---|---|---|
| 각 기체의 Pi | P1 | 기체 브링업, 바퀴, 라이다, 오도메트리 |
| 각 기체의 Pi | P2 | 지도 작성 시 Cartographer, 주행 시 Nav2 한 세트 |
| 각 기체의 Pi | P3 | 센서와 위치 추정 확인, 필요한 경우 지도 저장 |
| 노트북 | V | RViz2로 선택한 기체의 초기 위치 지정과 확인 |
| 노트북 | A, B, C | A는 Open-RMF 코어, B는 연결 검사와 Fleet Adapter, C는 작업 요청 |

SSH로 Pi에 접속한 창에서 입력하면 프로그램은 Pi에서 실행된다. `hostname`으로 실행 위치부터 확인한다. 노트북에서 실물용 Nav2나 Cartographer를 추가로 켜지 않는다. [Gazebo](../lessons/19-open-rmf/GAZEBO.md)와 모의 웹은 실기체를 연결하기 전에 종료한다.

## 1. 장치별 최초 설치

Pi와 노트북 모두 [ROS 2 Lyrical 및 개발 도구 설치](install.md#1-운영체제와-ros-설치)까지 완료한다. ROS 저장소 등록 후 `sudo apt install git build-essential cmake ros-dev-tools ros-lyrical-ros-base` 실행. Conda와 다른 ROS 배포판이 로드되지 않은 Bash에서 시작한다.

**새로 받는 경우** 각 장치에서 한 번씩 실행한다. 기본 브랜치에는 다중 로봇 실습이 없다.

```bash
mkdir -p ~/waffle_mpx
git clone --single-branch --branch feature/lesson19-open-rmf \
  https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle_mpx/src
cd ~/waffle_mpx
git -C src status -sb
git -C src rev-parse --short HEAD
```

**이미 `~/waffle_mpx/src`에 받은 경우** 작업 중인 변경 사항을 보존한다. `git status -sb`에 해당 브랜치가 표시되고 변경 파일이 없을 때만 아래 갱신 명령을 사용한다.

```bash
cd ~/waffle_mpx
git -C src branch --show-current
git -C src status -sb
test "$(git -C src branch --show-current)" = feature/lesson19-open-rmf &&
  test -z "$(git -C src status --porcelain)" &&
  git -C src pull --ff-only origin feature/lesson19-open-rmf
git -C src rev-parse --short HEAD
```

기존 시뮬레이션 폴더 `~/waffle-mpx-lyrical`에 개인 코드나 빌드 결과가 있으면 보존하고 실물용은 위 경로에 별도로 받는다. 두 폴더의 환경을 같은 터미널에 불러오지 않는다. 실물용 복제본으로 시뮬레이션 문서를 따라갈 때는 `~/waffle-mpx-lyrical`을 `~/waffle_mpx/src`로 바꿔 읽는다.

**현재 장치에 해당하는 한 줄만 실행.** 모두 `~/waffle_mpx`에서 실행한다. 먼저 설치 계획만 볼 때는 맨 뒤에 `--plan`을 붙인다.

| 장치 | 설치 및 빌드 | 설치 완료 표시 |
|---|---|---|
| 팔 장착 Pi, manipulation 펌웨어 | `bash src/tools/install_waffle.bash pi` | `[pi] 설치 항목 확인 완료` |
| 기본형 Pi, Waffle Pi 기본 펌웨어 | `bash src/tools/install_waffle.bash pi-base` | `[pi-base] 설치 항목 확인 완료` |
| 관제 노트북 | `bash src/tools/install_waffle.bash laptop` | `[nav2] 설치 항목 확인 완료` |

Pi의 설치기는 Cartographer 3개 패키지의 설치 후보를 확인한다. 후보가 빠지면 [고정 버전과 패치](install.md#22-pi에서-cartographer-소스-빌드)로 `~/carto_ws`에서 소스 빌드한다. 기존 소스 버전이 다르면 중단한다. 메모리가 부족하면 `WAFFLE_JOBS=1 bash src/tools/install_waffle.bash pi`처럼 재시도한다. 노트북의 `nav2` 검사는 위치 확인과 액션 연결에 필요한 프로그램을 검사한다. 설치기는 펌웨어를 기록하거나 장치를 기동하지 않는다.

기본형은 일부 배포 패키지에서 공유 라이브러리가 누락되는 문제를 피하기 위해 [ROBOTIS의 고정 버전](https://github.com/ROBOTIS-GIT/turtlebot3/tree/b29229d27a3d362132aff7665d3d249759c15bcb/turtlebot3_node)을 `~/waffle_mpx/.tb3_base`에 따로 빌드한다. 설치 후 실행 파일의 로딩까지 검사한다.

설치 상태만 다시 확인할 때는 마지막 인자에 `pi`, `pi-base`, `nav2` 중 해당 값을 입력한다.

```bash
cd ~/waffle_mpx
source src/tools/lyrical_env.bash
bash src/lessons/19-open-rmf/check_setup.bash pi
```

## 2. 팀 번호와 기체 이름

모든 장치의 **새 터미널마다** `export WAFFLE_TEAM=1`의 1을 소속 팀 번호로 바꾼다. 같은 팀은 같은 번호를 사용한다. 기체 스티커, Pi의 이름 인자, RViz 창의 이름 인자를 대조한다. `ROS_DOMAIN_ID`는 환경 파일에서 결정한다.

| 팀 | RMF | waffle1 | waffle2 | waffle3 | waffle4 |
|---|---:|---:|---:|---:|---:|
| 1 | 29 | 51 | 52 | 53 | 54 |
| 2 | 30 | 35 | 36 | 37 | 38 |
| 3 | 31 | 39 | 40 | 41 | 42 |
| 4 | 32 | 43 | 44 | 45 | 46 |
| 5 | 33 | 47 | 48 | 49 | 50 |
| 6 | 34 | 55 | 56 | 57 | 58 |

팀 번호를 생략하면 1팀으로 동작한다. 같은 네트워크에서 같은 번호를 중복 사용하지 않는다. 동일 LAN에서 서로 탐색할 수 있어야 한다. `timedatectl status`로 시각 동기화와 시간대를 확인한다. 시뮬레이션용 `LOCALHOST` 설정은 `waffle_env.bash`가 해제한다.

여러 노드가 기동할 때 탐색 패킷이 몰릴 수 있다. 실물용 환경 파일은 기존 Fast DDS 설정이 없으면 [실물 프로필](../tools/waffle_fastdds.xml)을 읽는다. UDP 수신 버퍼를 2 MiB로 요청하며 실제 크기는 운영체제의 상한에 따라 달라진다. 시스템 설정은 변경하지 않는다. `echo "$FASTDDS_DEFAULT_PROFILES_FILE"`로 선택한 파일을 확인한다.

## 3. 각 Pi에서 브링업

**P1·P2·P3 공통 준비**. 각 창에서 먼저 다음 세 줄을 입력한다. 2호기 Pi에서는 `waffle2`, 3호기 Pi에서는 `waffle3`로 변경한다. 실패하면 다음 명령을 실행하지 않는다.

```bash
cd ~/waffle_mpx
export WAFFLE_TEAM=1
source src/tools/waffle_env.bash waffle1
```

**P1**에서 `ls -l /dev/serial/by-id /dev/serial/by-path`로 OpenCR과 LDS-03 포트를 구분한다. `id -nG`에 dialout이 빠졌으면 `sudo usermod -aG dialout "$USER"` 후 다시 로그인한다. 접힌 팔을 포함한 차체 주변을 비우고 현장 정지 수단을 확보한다. 아래 두 명령 중 **장비와 펌웨어가 일치하는 하나만** 사용한다. 포트는 확인한 값으로 바꾼다.

팔 장착형 · [OpenCR manipulation 펌웨어](https://emanual.robotis.com/docs/en/platform/turtlebot3/manipulation/). 팔 연결 검사 유지. 카메라를 쓰지 않을 때는 다음과 같이 실행한다.

```bash
ros2 launch turtlebot3_manipulation_bringup robot.launch.py mode:=hardware camera:=false \
  opencr_port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
```

기본형 · [기본 Waffle Pi용 OpenCR](https://emanual.robotis.com/docs/en/platform/turtlebot3/opencr_setup/)과 LDS-03, `turtlebot3_node` 사용. 팔 장착형의 연결 오류가 발생하면 포트와 펌웨어부터 확인한다. 오류를 우회하기 위해 기본형 명령을 쓰지 않는다.

```bash
ros2 launch turtlebot3_manipulation_bringup base.launch.py \
  opencr_port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
```

**P3**에서 센서를 확인한다. `/robot_description` 발행자가 해당 기체의 `waffle1_state_publisher`처럼 한 개만 보여야 한다. 아래 두 센서에서 메시지가 들어오지 않으면 Nav2 시작 전에 포트·도메인·드라이버부터 점검한다.

```bash
ros2 topic info /robot_description -v
ros2 topic echo /scan --once --field header --qos-reliability best_effort
ros2 topic echo /odom --once --field header
```

팔 장착형은 `ros2 control list_controllers`와 `ros2 control list_hardware_interfaces | grep battery`로 확인한다. 기본형은 `ros2 topic echo /battery_state --once --qos-reliability best_effort`로 원시 메시지를 확인한다. 장착형의 상태 인터페이스와 ROS 토픽을 구분한다. RMF 예제의 잔량 표시값은 100%로 고정되어 있다.

## 4. 위치 추정 준비

세 Pi에서 한 대씩 Cartographer의 위치 갱신과 센서 정렬을 확인하고 각각 종료한다. 다음은 1호기 예시다. 다른 기체는 이름을 바꿔 반복한다. 4단계의 공통 파일 저장은 한 대에서만 진행한다. 이미 확인한 현장 자료가 있으면 기존 파일을 사용한다.

1. **P2**에서 `ros2 launch turtlebot3_manipulation_cartographer cartographer.launch.py start_rviz:=false` 실행.
2. **노트북 V**에서 5절의 RViz2 명령으로 1호기 선택. 장애물과 라이다 정렬 확인.
3. **P3**에서 `ros2 run turtlebot3_manipulation_bringup teleop` 실행. 비어 있는 구역에서 W/S로 전후진, A/D로 회전, 스페이스로 정지. 정지 확인 후 Esc로 종료.
4. **P3**에서 `ros2 run nav2_map_server map_saver_cli -f "$HOME/waffle_map"` 실행. 같은 이름의 자료가 있으면 다른 저장 이름을 사용한다.
5. **P2**에서 Ctrl+C로 Cartographer 종료. `waffle_map.yaml`과 YAML의 `image`가 가리키는 파일을 각 Pi에 함께 복사한다. 세 Pi에서 `sha256sum ~/waffle_map.yaml ~/waffle_map.pgm` 결과와 참조 경로를 대조한다. 저장 형식이 다르면 실제 파일명을 쓴다.

## 5. 각 Pi에서 Nav2, 노트북에서 초기 위치 지정

**각 Pi P2**에서 한 대씩 실행한다. P2에 `Nav2 활성화 완료`가 표시되고 P3 검사까지 마친 뒤 다음 기체를 켠다. 같은 계정과 ROS_HOME을 쓰는 한 장치에서는 기동 단계가 겹치면 앞선 활성화가 끝날 때까지 대기한다. 같은 도메인의 중복 실행은 거부한다. 20·21강 경기장 전용 `real_nav2.bash`와 동시에 켜지 않는다.

```bash
python3 src/tools/nav2_session.py "$HOME/waffle_map.yaml"
```

**노트북 V**에서 해당 Pi와 같은 팀과 이름을 선택한다. P2에서 활성화가 시작되면 120초 안에 초기 위치를 지정한다. RViz 창에서 Fixed Frame을 `map`으로 설정하고 **2D Pose Estimate**로 실제 위치를 찍어 전방으로 드래그한다. 벽과 레이저 점이 맞는지 확인한다. **Nav2 Goal**은 이동 명령이므로 초기화 용도로 누르지 않는다.

```bash
cd ~/waffle_mpx
export WAFFLE_TEAM=1
source src/tools/waffle_env.bash waffle1 &&
rviz2 -d "$(ros2 pkg prefix --share nav2_bringup)/rviz/nav2_default_view.rviz"
```

**P3**에서 아래 두 노드가 `active`이고 액션 서버가 한 개인지 확인한다. TF 확인은 Ctrl+C로 마친다. V에서 RViz만 닫고 다음 호기의 P2 → V → P3 순서로 반복한다. 앞 기체의 P1과 P2는 유지한다.

```bash
ros2 lifecycle get /bt_navigator --spin-time 2
ros2 lifecycle get /controller_server --spin-time 2
ros2 action info /navigate_to_pose
ros2 run tf2_ros tf2_echo map base_link
```

## 6. 노트북에서 세 대 연결 검사

**A·B·C 각 창**에서 먼저 실행한다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
export WAFFLE_TEAM=1
source ../../tools/waffle_env.bash rmf
```

**B**에서 아래 명령으로 이름, TF와 액션 서버를 조회한다. RMF 코어 없이도 가능하다. 각 기체의 `domain`, `map`, `age`와 마지막 `Read-only preflight complete. No goals sent.`를 확인한다. 예제 좌표 기준 `home_error`는 현장 정렬을 보증하지 않는다.

```bash
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3
```

**개별 주행 시험**은 [현장 경로 작성과 한 대씩 시험하는 절차](../lessons/19-open-rmf/NAV2.md#3-현장의-좌표로-경로-만들기)를 먼저 확인한다. `lab.site.yaml`은 현장에서 검증한 좌표로 준비한다. 첫 시험에서는 1호기만 연결한다. 세 명령은 해당 창에서 **순서대로** 실행한다.

| 창 | 조건 | 명령 |
|---|---|---|
| A | 현장 경로 및 정지 수단 확인 | `ros2 launch "$PWD/core.launch.py"` |
| B | `python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml` 검사 후에만 | `python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml --enable-motion` |
| C | `READY nav2 waffle1` 확인, 이동 구역 확보 | `python3 task.py patrol goal1 --robot waffle1` |

`patrol`은 지정 기체의 지점 이동 예제다. 공유 통로의 기존 진입 보류 조건은 유지된다. 편대 추종, 기체 간 상태 중계, 이탈·재합류, 잔량 판단, 통신 두절 대응과 측정 기록은 팀별 구현 범위다.

## 7. 종료와 재시작

1. 이동 작업이 있으면 C에서 `python3 task.py cancel 작업ID`로 취소하고 실제 정지와 목표 종료를 확인한다. 통신이 끊겨 정지 여부를 알 수 없으면 현장 정지 수단을 사용한다.
2. B의 어댑터, A의 코어 순서로 Ctrl+C. 각 Pi에서 **P1은 유지한 채 P2만** Ctrl+C를 한 번 누른다. 실행기가 Nav2 관리 노드에 종료를 요청한 뒤 자기 세션을 정리한다.
3. P3에서 `ros2 node list --no-daemon --spin-time 2` 실행. `/lifecycle_manager_nav2`와 `/bt_navigator`가 사라진 후에만 P2를 재시작한다. 사용을 마치면 P1도 종료한다.

| 증상 | 먼저 확인할 곳 |
|---|---|
| `No module named waffle_identity` | 같은 복제본에서 장치별 설치기 재실행 후 새 터미널에서 환경 로드 |
| `No module named rmf_adapter` | 노트북에서 `laptop` 설치 완료 여부와 시스템 Python 확인 |
| `waiting for arena map` | 해당 기체의 지도 서버 활성 상태, 20강 전용 설정과 기체 도메인 확인 |
| `활성화 실패` | 브링업, `/scan`, `/odom`, 초기 위치와 중복 노드 점검. `action server not available`이 반복되면 P1·P2·P3의 팀과 Fast DDS 설정, `nstat -az UdpRcvbufErrors` 증가 여부를 확인. 정지와 잔류 노드 확인 후 해당 기체 P2만 재시작 |
| 웹이 이미 실행 중 | 모의 실습의 기존 창과 3019·3000·8000 포트 확인. 실행 중인 웹을 먼저 해당 창에서 종료 |
