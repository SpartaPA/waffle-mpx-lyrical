# 20강 실습 순서표 · 터틀봇 네 대에 작업 배정하기

노트북 한 대에서 터미널 세 개를 열어 Gazebo 주행 두 회차를 비교합니다. 1~9단계는 실물 로봇과 연결하지 않고 진행합니다.

[Python 과제](../physical-ai/guides/20.md) · [실기체 연결](HARDWARE.md) · [지정 배정 영상](media/cross.mp4) · [자동 배정 영상](media/auto.mp4)

[비용 가중치 실험](#같은-입력에서-대기-비용만-바꾸기) · [RMF·Nav2 튜닝 실험](#10-gazebo에서-rmf와-nav2-설정-비교하기)

## 장치별 실행 위치

**이 실습의 실기체 구성에서는 관제 노트북 한 대에 Nav2 네 세트를 띄웁니다.** 각 세트는 로봇 한 대의 위치를 추정하고 경로와 속도를 계산합니다. 라즈베리파이 네 대는 각각 자기 로봇의 센서와 구동 장치를 연결합니다.

| 장치 | 실행하는 프로그램 | 확인할 것 |
|---|---|---|
| 실물 터틀봇의 라즈베리파이 4대 | 각자 [robot.launch.py](../../turtlebot3_manipulation_bringup/launch/robot.launch.py)로 브링업 | 라이다, 오도메트리, 로봇 상태, 구동 제어 |
| 관제 노트북 1대 | [real_nav2.bash](real_nav2.bash)를 로봇별로 한 번씩 실행 | 각각 지도 서버, AMCL, 경로 계획기, 제어기, 내비게이터 |
| 같은 노트북 | Open-RMF, Fleet Adapter, RViz | 작업 배정, 로봇별 목표 전달, 초기 위치 설정 |

예를 들어 노트북의 1호기 Nav2가 51번 도메인에서 1호기의 `/scan`과 `/odom`을 읽고 `/cmd_vel`을 보냅니다. 1호기 Pi의 구동 제어기가 같은 도메인에서 이 명령을 받습니다. **도메인 번호는 통신 상대를 구분합니다. 프로그램이 실행되는 장치는 명령을 입력한 곳입니다.** Pi에 SSH로 접속한 셸에서 실행하면 그 프로그램은 Pi에서 돌아갑니다.

| 구분 | RMF 관제 | waffle1 | waffle2 | waffle3 | waffle4 |
|---|---:|---:|---:|---:|---:|
| 시뮬레이션 | 19 | 81 | 82 | 83 | 84 |
| 실기체 한 팀 | 29 | 51 | 52 | 53 | 54 |

가제보에서는 [20강 실행기](gazebo.bash)가 노트북 안에서 [Nav2 네 세트](arena/navigation.launch.py)를 자동으로 시작합니다. 위치는 Gazebo 좌표를 사용하고 2D 스캔은 지도 벽과 다른 로봇의 위치로 계산합니다. 실기체에서 필요한 RViz 초기 위치 지정은 생략합니다.

## 터미널 준비

Ubuntu 그래픽 데스크톱에서 새 Bash 터미널 A·B·C를 엽니다. 다른 ROS 배포판이나 Conda 환경을 불러온 터미널은 피하세요. 각 블록은 표시된 터미널에 순서대로 입력합니다.

| 터미널 | 용도 | 계속 켜 둘 때 |
|---|---|---|
| A | 설치 확인, Gazebo·Nav2·RMF 시작과 종료 | 각 주행이 끝나고 기록을 저장할 때까지 |
| B | Nav2 상태 확인, 작업 전송, 결과 비교 | 두 회차가 모두 끝날 때까지 |
| C | Python 코드 수정, 한 로봇의 ROS 2 토픽 관찰 | 속도 출력을 멈출 때는 이 창에서 Ctrl+C |

## 1. 터미널 A에서 저장소와 환경 준비

이 문서는 저장소 위치가 `~/waffle-mpx-lyrical`인 경우입니다. 다른 곳에 받은 팀은 모든 `cd`에서 이 부분만 실제 저장소 루트로 바꿉니다. 다음 두 방법 중 하나만 실행하세요.

**이미 받은 경우**

```bash
cd ~/waffle-mpx-lyrical
git status --short --branch
git branch --show-current
```

브랜치가 `feature/lesson19-open-rmf`이면 다음을 실행합니다. 다른 브랜치나 작업 중인 변경이 보이면 먼저 작업을 보존하고 실습 브랜치가 있는 폴더를 확인하세요.

```bash
git pull --ff-only origin feature/lesson19-open-rmf
```

`git pull --ff-only`가 실패하면 기존 폴더를 보존하고 빈 경로에 새로 받으세요. 예를 들어 아래 명령으로 받은 뒤 이후 단계의 `~/waffle-mpx-lyrical`을 `~/waffle-lab`으로 바꿉니다. 이전에 수정한 `work/` 파일은 필요한 것만 새 폴더로 복사하세요.

```bash
git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle-lab
```

**처음 받는 경우**

```bash
cd ~
git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
```

**신규 PC에서 한 번만 설치**

[ROS 2 Lyrical](../19-open-rmf/INSTALL.md#2-ros-2-lyrical) → [Open-RMF](../19-open-rmf/INSTALL.md#3-open-rmf) → [Gazebo Jetty](../19-open-rmf/INSTALL.md#4-gazebo-jetty) → [Docker와 웹](../19-open-rmf/INSTALL.md#5-docker와-웹) 순서로 준비합니다. ROS 패키지 저장소 설정이 끝난 PC에서 Nav2와 실습 패키지를 설치합니다. 준비된 PC는 바로 설치 검사로 이동합니다.

```bash
sudo apt update
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup \
  python3-numpy python3-pil python3-yaml python3-tk
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
ROS_DOMAIN_ID=19 docker compose -f ../19-open-rmf/web/compose.yaml pull
```

**실습 전 설치 검사**

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
bash check_setup.bash
```

마지막에 `[20강] 지도, 경로, Nav2 구성 확인 완료`가 나오면 A를 그대로 두고 C로 이동합니다. 아직 주행 요청은 보내지 않습니다.

## 2. 터미널 C에서 비용 함수 수정

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 20
nano work/20.py
```

첫 실행은 이동 시간만 비교하므로 일부 시험이 실패합니다. 이전에 수정한 파일이 있으면 기존 코드가 유지됩니다. `starter/20.py`는 원본이고 수정할 파일은 `work/20.py`입니다.

이미 `work/20.py`가 있으면 업데이트 후에도 그대로 남습니다. [주석이 달린 시작 코드](../physical-ai/starter/20.py)를 옆에 열거나 `diff -u starter/20.py work/20.py`로 차이만 확인하세요. `-`는 시작 파일에만 있는 줄, `+`는 작업 파일에만 있는 줄입니다. 파일을 복사해 덮어쓰면 본인이 작성한 내용이 사라집니다.

| 입력 | 의미 |
|---|---|
| `kg` | 이번에 운반할 물체의 질량 |
| `name` | 로봇 이름 |
| `drive`, `wait` | 이동 시간과 대기 시간, 단위는 초 |
| `limit` | 로봇의 가상 적재 한도, 단위는 kg |

**과제**　한도보다 무거운 물체를 맡길 수 없는 로봇을 제외합니다. 남은 로봇의 `drive + wait`를 비교합니다. 동점이면 이름순, 후보가 없으면 `"보류"`를 반환합니다.

nano에서 **Ctrl+O → Enter → Ctrl+X**로 저장하고 나옵니다.

```bash
python3 lab.py 20
```

`기본 시험 4/4 통과`를 확인한 뒤 `nano work/20.json`에서 `waffle3`의 대기를 4초에서 14초로 바꾸세요. 다시 실행하고 담당자와 비용을 기록합니다.

## 3. 터미널 C에서 경기장 거리로 G1 담당자 예측

![시뮬레이션의 출발점 H1~H4, 목적지 G1~G4와 공용 통로](images/arena.png)

지도에서 출발점과 G1을 찾고 화살표를 따라 이동 경로를 확인합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
python3 arena_cost.py goal1
python3 arena_cost.py goal1 --wait 0 0 0 30
```

두 명령은 `work/20.py`의 `solve()`를 호출합니다. 대기 시간을 바꾼 뒤 결과를 비교하세요. 이 단계에서는 RMF 설정을 바꾸거나 로봇에 목표를 전송하지 않습니다.

### 같은 입력에서 대기 비용만 바꾸기

[arena_cost.py](arena_cost.py)는 [일방통행 경로](arena/graph.yaml)의 구간 길이를 더한 뒤 속도로 나눕니다. 예를 들어 1.2 m를 0.2 m/s로 가는 데 6초가 걸립니다. 대기 3초가 있다면 예상 시간은 9초입니다. 대기 1초에 2점을 부여하면 점수는 `6 + 2 × 3 = 12`입니다.

1. 터미널 C의 `20-task-allocation`에서 `python3 arena_cost.py goal1 --wait 0 0 0 6`을 실행합니다. 숫자 네 개는 1~4호기의 대기 초입니다.
2. `nano ../physical-ai/work/20.py`로 열고 본인이 작성한 비용 계산식에서 대기 항만 `2 * wait`로 바꿉니다. 첫 명령을 다시 실행하고 2호기와 4호기의 점수와 담당자를 비교합니다.
3. 출력 표의 합계는 항상 초 단위입니다. 가중치는 아래의 담당자 선택에만 쓰입니다. 원래 식으로 돌리고 `(cd ../physical-ai && python3 lab.py 20)`으로 다시 검사합니다.

이 계산은 출발점에서 목적지 한 곳까지의 예측입니다. RMF의 자동 배정에서는 [요청 생성](../19-open-rmf/task.py) → [디스패처](../19-open-rmf/core.launch.py) → [플릿 어댑터](../19-open-rmf/fleet.py) 순으로 따라가 보세요. `--robot`으로 지정한 작업은 이미 담당자가 정해져 있습니다.

## 4. 터미널 A에서 Gazebo와 관제 시작

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
bash gazebo.bash
```

A는 계속 켜 둡니다. 네 대가 고정이므로 `4`를 붙이지 마세요. **20강 실행기의 숫자 인자는 관제 도메인**입니다. 기본 실습은 19번입니다.

> 여섯 팀이 각자 노트북을 쓰면 1~6팀에 61~66을 선택할 수 있습니다. 예를 들어 1팀은 두 회차 모두 A에서 `bash gazebo.bash 61`을 사용하고 B의 `ROS_DOMAIN_ID`를 61로 맞춥니다. C에서 보는 가상 로봇 번호는 81~84로 유지합니다.

다음 문구가 나올 때까지 기다립니다.

```text
READY gazebo waffle1 waffle2 waffle3 waffle4
```

[한국어 관제](http://localhost:3019/)에서 네 기체가 H1~H4에 있고 완료 **0/0**인지 확인합니다. [Robots](http://localhost:3000/robots)에서 공용 구간을, [Tasks](http://localhost:3000/tasks)에서 작업 상태를 봅니다. 이 주소는 시뮬레이션을 실행한 노트북에서 엽니다.

## 5. 터미널 B에서 RMF 설정과 Nav2 네 대 검사

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=19
python3 ../20-task-allocation/check_nav2.py
```

B는 공통 요청 프로그램이 있는 `19-open-rmf` 폴더에서 사용합니다. **B를 새로 열 때마다** 환경 설정을 다시 실행합니다. `check_nav2.py`는 81~84를 각각 직접 조회합니다. 네 줄 모두 `active`와 `/navigate_to_pose 1개`가 나와야 합니다. B는 작업 전송을 위해 관제 도메인에 그대로 둡니다.

## 6. 터미널 C에서 1호기만 관찰

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=81
ros2 node list --no-daemon --spin-time 2
ros2 topic list --no-daemon --spin-time 2
ros2 lifecycle get /bt_navigator --spin-time 2
ros2 lifecycle get /controller_server --spin-time 2
ros2 action info /navigate_to_pose
```

두 노드가 `active`이고 액션 서버가 1개인지 확인합니다. 탐색 직후 0개가 보이면 잠시 뒤 다시 조회합니다. 다른 로봇을 보려면 **C에서만** `export ROS_DOMAIN_ID=82`, `83`, `84` 중 원하는 번호로 바꿉니다.

설정 파일을 바꿨다면 같은 C에서 실행 중인 1호기의 값도 확인하세요. YAML에서 `FollowPath` 아래에 들여쓴 키는 조회할 때 점으로 잇습니다. 아래 두 명령은 설정을 읽기만 합니다.

```bash
ros2 param get /controller_server FollowPath.max_linear_vel --no-daemon
ros2 param get /controller_server FollowPath.lookahead_dist --no-daemon
```

다음 명령을 켜 둔 뒤 B로 이동하세요. 아직 속도 메시지가 오지 않아도 됩니다.

```bash
ros2 topic echo /cmd_vel geometry_msgs/msg/TwistStamped --field twist --no-daemon
```

## 7. 1회차 지정 배정

**B에서 한 번만 전송합니다.** 웹의 **지정 배정** 버튼도 같은 명령을 실행합니다. 둘 중 하나만 사용합니다.

```bash
python3 task.py cross 4
```

1호기는 G1, 2호기는 G2, 3호기는 G3, 4호기는 G4를 맡습니다. `queued`는 요청이 접수된 상태입니다.

**C와 관제 화면을 함께 봅니다.** 1호기 직진 중에는 `linear.x`, 모서리 회전 중에는 `angular.z`의 변화를 확인하세요. 값이 0에 가깝다고 작업 완료를 단정할 수는 없습니다. 통로 점유자와 배정 후 대기 중인 로봇을 각각 찾으세요. 관찰을 마치면 **C에서 Ctrl+C**로 출력만 멈춥니다.

![지정 배정 중 관제 화면](images/cross.png)

**B에서 결과를 기록합니다.** 웹의 누적 완료가 **4/4**가 된 뒤 실행합니다.

```bash
python3 report.py
```

`completed: 4/4`인지 확인합니다. 첫 줄의 폴더 경로를 **지정 배정**으로 메모합니다. 이 폴더의 `tasks.csv`, `states.csv`, `nav2.csv`가 자동 저장됩니다.

## 8. 2회차 자동 배정

1. **A에서 Ctrl+C를 한 번** 누릅니다. 종료 문구가 뜨고 셸 입력 줄이 돌아올 때까지 기다립니다. B는 그대로 둡니다.
2. **A에서 시뮬레이션을 다시 켭니다.** 두 회차를 분리하려면 웹의 출발점 복귀 버튼을 사용하지 마세요. 복귀 작업 네 건도 첫 기록에 포함됩니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
bash gazebo.bash
```

3. `READY`와 네 기체 이름이 보이면 웹을 새로 고칩니다. H1~H4와 완료 **0/0**을 확인합니다.
4. **B에서** 다시 Nav2를 확인한 뒤 목적지 네 곳을 요청합니다. 이때 담당 로봇은 지정하지 않습니다.

```bash
python3 ../20-task-allocation/check_nav2.py && python3 task.py workload
```

5. **4/4 완료 뒤 B에서** 아래를 실행합니다. 첫 줄의 경로를 **자동 배정**으로 메모합니다.

```bash
python3 report.py
```

![자동 배정 완료 후 관제 화면](images/auto.png)

## 9. B에서 비교하고 A에서 종료

**B에서** 최근 20강 Gazebo 두 회차를 비교합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
python3 ../20-task-allocation/compare.py
```

출력의 폴더 이름이 메모한 두 폴더와 일치하는지 확인합니다. 도중에 재시작한 기록이 섞였다면 아래 명령을 한 줄씩 실행하고, 물어볼 때 각 폴더의 절대 경로를 입력합니다.

```bash
read -r -p "지정 배정 폴더 > " CROSS
read -r -p "자동 배정 폴더 > " AUTO
python3 ../20-task-allocation/compare.py "$CROSS" "$AUTO"
```

**A에서 Ctrl+C**를 한 번 누릅니다. `모의 실습을 종료했습니다.`와 셸 입력 줄을 확인합니다. C에서 관찰 명령이 실행 중이면 Ctrl+C로 끝냅니다.

### 두 회차 기록표

| 측정 항목 | 지정 배정 | 자동 배정 |
|---|---|---|
| G1·G2·G3·G4 담당 호기 | | |
| 완료 작업 수 | | |
| 합산 이동 거리(m) | | |
| 첫 작업 기록부터 마지막 완료까지(초) | | |
| 네 로봇의 WAIT 합계(초) | | |
| Nav2 구간 성공 / 전송 | | |

비교표와 함께 `lessons/physical-ai`의 `work/20.py`, `work/20.json`, `results/20.json`을 저장하세요.

### 시뮬레이터를 켤 수 없을 때

저장소에 포함된 두 영상과 같은 실행 기록을 사용합니다. 아래 명령은 저장된 CSV만 읽습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
python3 compare.py example/cross example/auto
```

## 10. Gazebo에서 RMF와 Nav2 설정 비교하기

**기본값과 변경값 모두 자동 배정 `workload`로 실행합니다.** `cross 4`는 담당자와 방문 지점이 미리 정해져 있어 튜닝 비교에서 제외합니다. 아래 표에서 한 줄만 골라 한 쌍의 기록을 만드세요.

| 실험 | 수정 파일과 키 | 기본값 → 실험값 | 비교할 항목 |
|---|---|---|---|
| RMF의 직진 시간 예측 | [arena/fleet.yaml](arena/fleet.yaml) `limits.linear`의 첫 값 | `[0.185, 0.35]` → `[0.16, 0.35]` | 목적지별 담당자, WAIT 합계, 마지막 완료까지 걸린 시간 |
| 디스패처가 입찰을 받는 시간 | [core.launch.py](../19-open-rmf/core.launch.py) `bidding_time_window` | `2.0` → `3.0`초 | 요청 명령이 돌아올 때까지 걸린 시간 |
| Nav2의 직진 속도 상한 | [arena/nav2.yaml](arena/nav2.yaml) `FollowPath.max_linear_vel` | `0.20` → `0.16` m/s | 모서리에서의 위치와 방향, 구간 성공·취소 수, 주행 시간 |

1. **A**에서 4단계처럼 기본 설정으로 시작합니다. **B**에서 5단계 환경을 설정하고 아래 명령을 실행합니다. `time` 뒤의 명령은 실제로 네 건을 보냅니다. 웹 버튼은 누르지 마세요.

   ```bash
   cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
   python3 ../20-task-allocation/check_nav2.py && { time python3 task.py workload; }
   ```

2. **B**에서 `real` 시간을 기록합니다. 이 값에는 ROS 연결과 네 건의 순차 응답 대기가 포함됩니다. 완료 **4/4**를 기다려 **A**의 `LOG` 경로를 기록하고 **A**에서 Ctrl+C로 종료합니다.
3. **C**에서 `cd ~/waffle-mpx-lyrical/lessons/20-task-allocation`을 실행합니다. 예를 들어 첫 실험은 `nano arena/fleet.yaml`로 첫 수치만 바꿉니다. 두 번째 실험의 경로는 `../19-open-rmf/core.launch.py`입니다. `git diff -- arena/fleet.yaml arena/nav2.yaml ../19-open-rmf/core.launch.py`로 변경한 값을 확인하세요.
4. **A**에서 같은 도메인으로 재시작해 H1~H4와 **0/0**을 확인합니다. 같은 명령으로 한 번 더 실행한 뒤 2번처럼 종료합니다. **B**에서 두 폴더를 실행 순서대로 지정합니다.

   ```bash
   read -r -p "기본값 LOG 경로 > " BEFORE
   read -r -p "변경값 LOG 경로 > " AFTER
   python3 ../20-task-allocation/compare.py "$BEFORE" "$AFTER"
   ```

5. **C**에서 바꾼 값 하나를 원래 값으로 돌리고 같은 `git diff`로 확인합니다. `core.launch.py`는 19강과 공유하고 [실물용 실행기](real_nav2.bash)도 경기장의 제어기 설정을 읽습니다. 실물 연결 전에 반드시 복구하세요.

**기록을 해석하는 방법**

- [플릿의 기본 비용 계산](https://github.com/open-rmf/rmf_task/blob/main/rmf_task/src/rmf_task/BinaryPriorityCostCalculator.cpp)에서 같은 우선순위의 일반 작업을 모두 배정한 계획은 각 작업의 `예상 완료 시각 − 가장 이른 시작 가능 시각`을 합산합니다. [디스패처](https://github.com/open-rmf/rmf_ros2/blob/main/rmf_task_ros2/src/rmf_task_ros2/Dispatcher.cpp)의 [기본 평가 방식](https://github.com/open-rmf/rmf_ros2/blob/main/rmf_task_ros2/src/rmf_task_ros2/bidding/Auctioneer.cpp)은 플릿별 제안에서 요청한 작업의 예상 완료 시각을 비교합니다. 이 실습은 한 플릿에 네 대가 등록되어 있어 플릿 내부에서 담당자를 계획합니다.
- [compare.py](compare.py)의 경과 시간은 첫 작업 이벤트부터 마지막 완료까지입니다. 첫 이벤트 전의 입찰 대기는 빠질 수 있습니다. [기록 코드](../19-open-rmf/record.py)에서 `WAIT`는 작업이 있으나 구동기가 주행 목표를 처리하지 않는 상태입니다. 두 기체가 동시에 3초씩 기다리면 WAIT 합계는 6초입니다.
- 정체가 보이면 `states.csv`의 `t_s`, `goal`, `claimant_C` 등과 `nav2.csv`의 `send`, `result`를 대조하세요. [진입 검사](../19-open-rmf/arena_guard.py)의 `acquire()`가 보류하면 다음 주기에 다시 검사합니다. `FLEET STOP`이 뜨면 직전 오류부터 확인하세요. 충돌 검사와 차체 크기는 유지합니다.
- 담당자가 같아도 이동 시간과 대기가 달라질 수 있습니다. 모서리에서 흔들리면 `states.csv`의 `x`, `y`, `yaw` 변화를 같은 구간에서 비교하고 [Nav2 경로 추종 설정](https://docs.nav2.org/configuration/packages/configuring-regulated-pp.html)에서 `lookahead_dist`와 `rotate_to_heading_min_angle`의 역할을 확인하세요.

## 부록. 실기체로 옮길 때 입력할 장치 구분

아래는 실물 연결을 준비할 때 참고하는 순서입니다. 실물 워크스페이스는 [장치별 설치와 빌드](../19-open-rmf/INSTALL.md#7-실물-장비)를 먼저 마쳐야 합니다. 실기체 주행은 현장 검증 전입니다.

1. **각 Pi의 셸**에서 [실기체 브링업](HARDWARE.md#2-pi-네-대에서-각각-브링업)을 실행합니다. 1호기 Pi는 `waffle1`, 2호기 Pi는 `waffle2`처럼 지정합니다. Pi가 센서와 구동 장치를 연결합니다.
2. **관제 노트북**에서 시뮬레이터를 종료하고 새 터미널을 엽니다. 실물용으로 빌드한 저장소 루트에서 아래처럼 네 설정을 먼저 확인합니다. `--check`는 설정 파일만 만들어 보고 종료합니다.

```bash
for n in 1 2 3 4; do
  bash lessons/20-task-allocation/real_nav2.bash "waffle$n" --check || break
done
```

3. **노트북의 별도 터미널 네 개**에서 각각 실물용 저장소 루트로 이동해 아래 표에 해당하는 한 줄만 실행합니다. 1호기 위치부터 확인하고 다음 기체를 추가합니다.

| 관제 노트북 창 | 실행할 명령 | 같은 도메인의 Pi |
|---|---|---|
| Nav2 1 | `bash lessons/20-task-allocation/real_nav2.bash waffle1` | 1호기 · 51 |
| Nav2 2 | `bash lessons/20-task-allocation/real_nav2.bash waffle2` | 2호기 · 52 |
| Nav2 3 | `bash lessons/20-task-allocation/real_nav2.bash waffle3` | 3호기 · 53 |
| Nav2 4 | `bash lessons/20-task-allocation/real_nav2.bash waffle4` | 4호기 · 54 |

4. **노트북의 RViz**는 51~54번 환경을 하나씩 선택해 다시 엽니다. `2D Pose Estimate`로 실제 로봇의 위치와 전방을 지정합니다. 한 대를 마치면 RViz만 닫고 해당 Nav2는 계속 켜 둡니다. 기체 위치가 맞는지 확인하기 전에는 주행 명령을 보내지 않습니다.
5. **노트북의 관제 터미널**에서는 29번 도메인으로 RMF를 실행합니다. [실기체 연결 가이드](HARDWARE.md)의 읽기 전용 검사, 현장 경로 확인, 단독 주행 확인 후 네 대를 연결합니다. 실물에서는 `LOCALHOST` 전용 시뮬레이션 설정을 사용하지 않습니다.

노트북에서 Nav2를 실행 중인 도메인에 Pi 쪽 Nav2까지 중복 실행하지 마세요. 한 도메인에서 `/navigate_to_pose` 서버가 두 개 보이면 실습을 멈추고 중복 실행부터 확인합니다.
