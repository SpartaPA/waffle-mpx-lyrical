# 19강 · Open-RMF로 Waffle 1~4대 운영하기

**[20강으로 이어서 실습하기](../20-task-allocation/README.md)** · 같은 지도와 실행기로 지정 배정과 자동 배정을 한 회차씩 실행합니다. 두 회차의 담당 로봇과 이동 경로, 대기 시간을 비교합니다.

**[실기체 번호 설정과 연결 검사](NAV2.md)** · 각 Pi와 해당 Nav2에서 `source ~/waffle_mpx/src/tools/waffle_env.bash waffle1`처럼 기체를 선택합니다. 관제 터미널은 `rmf`를 사용합니다. 3호기만 따로 점검하려면 `python3 fleet.py --mode nav2 --names waffle3`를 실행합니다.

**[실습 순서표 열기](PRACTICE.md)** · 세팅 → 지도·도메인 설정 → 1대 주행 → 2·4대 교차 주행 → 자동 배정 → [속도 튜닝과 실측 결과](PRACTICE.md#6-튜닝) → 보고 지연 → 실물 Nav2 → 종료와 복구

**서로 마주 오는 두 로봇 중 누가 먼저 통로 C를 지나갈까?** 같은 지도를 두고 작업 배정, 통행 순서, 개별 로봇의 주행을 구분합니다. [Open-RMF Web](web/README.md)에서 통로 점유자와 대기자를 보고, 위치 보고가 끊겼을 때도 작업 담당자가 유지되는지 확인합니다.

**수업용 빠른 시작** · [설치 가이드](INSTALL.md)를 마친 후 이 폴더에서 `bash gazebo.bash 4`를 실행합니다. [한국어 실습 화면](http://localhost:3019/)에서 **교차 주행 시작 → 출발점 복귀 → 자동 배정** 순서로 진행합니다. [Gazebo 실행 화면과 단계별 설명](GAZEBO.md)

![Gazebo에서 Waffle 4대가 통로 C를 공유하는 모습](web/gazebo.png)

| 환경 | 필요한 장비 | 시작 방법 |
|---|---|---|
| Gazebo와 한국어 관제 | ROS 2 Lyrical, Gazebo Jetty, Docker Compose | `bash gazebo.bash 4` |
| 기록 재생 | GUI가 있는 PC와 Python | `python3 view.py --replay example --speed 3` |
| 모의 실습 | ROS 2 Lyrical PC 한 대 | `python3 demo.py --robots 2` |
| 공식 웹 대시보드 포함 | 위 PC와 Docker Compose | `python3 demo.py --robots 4 --web` |
| 실물 주행 | 관제 PC와 Waffle 1~4대 | [Nav2 연결과 주행 전 확인](NAV2.md) |

![실제 모의 주행 화면. waffle2가 통로 C를 점유하고 waffle4는 대기 중이다.](web/robots.png)

## 1. 설치

**[처음부터 설치하기](INSTALL.md)** · 수업용 Gazebo와 웹을 함께 쓰려면 설치 가이드 1~5절을 진행합니다. 이미 ROS 2 Lyrical이 설치되어 있으면 [Open-RMF 설치](INSTALL.md#3-open-rmf)부터 확인합니다.

| 필요한 내용 | 바로 가기 |
|---|---|
| 처음 받기 또는 기존 저장소 업데이트 | [클론과 브랜치 선택](INSTALL.md#1-저장소-받기) |
| Ubuntu 26.04 또는 24.04 amd64 | [운영체제별 ROS 설치](INSTALL.md#2-ros-2-lyrical) |
| 물리 시뮬레이션과 한국어 관제 | [Gazebo Jetty](INSTALL.md#4-gazebo-jetty) · [Docker와 웹](INSTALL.md#5-docker와-웹) |
| ROS 없이 예제 보기 | [기록 재생](INSTALL.md#6-기록-재생) |
| 실물 Waffle 1~4대 | [관제 PC와 Raspberry Pi 설치](INSTALL.md#7-실물-장비) |

**설치가 끝난 PC**에서는 실습 폴더에서 아래 명령을 실행합니다. 첫 줄은 설치 확인만 수행합니다.

```bash
bash check_setup.bash full
bash gazebo.bash 4
```

실행 후 [한국어 실습 화면](http://localhost:3019/)에서 **교차 주행 시작**을 누릅니다. 아래 2절은 Gazebo를 생략하고 기본 모의 주행을 실행하는 별도 방법입니다. 이미 Gazebo가 켜져 있다면 작업 요청용 터미널 B만 사용합니다.

## 2. 첫 실습은 터미널 두 개로 시작하기

**터미널 A**에서 4대와 웹을 시작합니다. 대수는 `--robots 1`부터 `--robots 4`까지입니다. 웹을 쓰지 않을 때는 `--web`만 뺍니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
python3 demo.py --robots 4 --web
```

`READY mock waffle1 waffle2 waffle3 waffle4`가 보이면 [한국어 실습 화면](http://localhost:3019/) 또는 [공식 Robots 화면](http://localhost:3000/robots)을 엽니다. 웹에서 교차 주행을 시작했으면 아래 터미널 명령을 중복 실행하지 않습니다. 모의 실습의 기본 도메인은 19이고 통신 범위는 이 PC입니다.

**터미널 B**에서 A와 같은 도메인을 지정하고 작업을 보냅니다. 2대로 시작했다면 마지막 줄을 `python3 task.py cross 2`로 바꿉니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=19 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
python3 task.py cross 4
```

- `queued`는 접수입니다. [Tasks 화면](http://localhost:3000/tasks)이나 A의 `TASK … completed`가 완료 기준입니다. `WORKING`인 로봇도 통로를 기다리며 정지할 수 있습니다.
- 웹 없이 보려면 B에서 `python3 view.py`를 실행합니다. 화면만 닫아도 실습은 계속됩니다. 평소와 다른 RMW를 쓰는 PC는 A와 B에서 같은 구현을 명시합니다.
- 완료 후 `python3 report.py`로 대기 시간과 처리량을 읽습니다. A에서 **Ctrl+C**를 누르면 이 실행기가 시작한 어댑터, 코어, 웹이 종료됩니다. 매 회차 A를 다시 시작하면 출발점이 초기화됩니다.
- 같은 PC에서 다른 도메인을 쓰려면 A에 `--domain 20`을 추가하고 B에서도 `ROS_DOMAIN_ID=20`으로 맞춥니다. 한 PC에서 웹은 한 세션만 실행합니다.

## 통로 C에서 무엇을 보나

```text
 home1    goal2                      goal1    home2
     \      |                          |      /
      \     |                          |     /
        west ========= C =========== east
      /     |                          |     \
     /      |                          |      \
 home3    goal4                      goal3    home4
```

[graph.yaml](config/graph.yaml)은 동일한 통로를 양방향으로 정의합니다. 입구 두 곳과 가운데 양방향 차선에 `mutex: C`가 있습니다. `cross 2`는 1번에게 `home1 → west → east → goal1`, 2번에게 반대 방향인 `home2 → east → west → goal2`를 요청합니다. 통로를 먼저 확보하는 순서는 실행마다 달라질 수 있습니다.

## 3. 실습 조건 변경

### 지정 배정과 자동 배정

아래는 **각각 독립된 예시**입니다. 출발점에서 새로 시작하고 이전 작업의 완료와 목적지의 비어 있음을 확인합니다. 지정 요청은 로봇을 직접 선택하고, 자동 요청은 디스패처가 입찰을 받아 플릿에 맡기고 어댑터가 담당 로봇을 고릅니다.

```bash
python3 task.py patrol goal1 --robot waffle1
python3 task.py patrol goal1
python3 task.py patrol goal2 goal1
```

특정 작업을 취소하려면 `python3 task.py cancel 작업ID`에서 작업ID를 터미널에 나온 전체 값으로 바꿉니다. 화면의 축약 ID는 쓸 수 없습니다. 응답이 늦으면 현재 작업 목록부터 확인합니다. 같은 명령을 다시 보내면 새 작업 ID가 생깁니다.

### 보고가 끊긴 4초

A를 종료한 뒤 아래 명령으로 재시작합니다. B에서는 앞서 설정한 모의 도메인을 그대로 사용합니다.

```bash
# A
python3 demo.py --robots 2 --drop-once waffle1
# B에서 READY 이후
python3 task.py cross 2
python3 view.py
```

1번이 처음 전진할 때 4초간 RMF에 보내는 위치 보고만 보류합니다. 실선 원은 마지막 보고, 점선 원은 모의 구동부의 현재 위치입니다. 이때 신규 배정 수락을 일시 중지하고 현재 작업 ID를 유지합니다. 관측이 돌아올 때까지 도착도 확정하지 않습니다. 실제 네트워크 장애는 이 시나리오보다 복잡합니다.

[저장된 실행 기록](example/)에서 `waffle1`의 최대 위치 차이는 **0.88m**였습니다. 이 모의 모델의 직진 속도 0.22m/s와 4초를 곱한 값입니다. 일반적으로 속도 상한이 `v_max`이고 마지막 보고 뒤 `Δt`가 지났다면, 그동안 이동한 거리는 최대 `v_max × Δt`입니다. 측위 오차는 별도로 고려합니다.

```bash
python3 view.py --replay example --speed 3
python3 report.py example
```

### 1~4대의 처리량 비교

`cross N`은 대수에 따라 작업 수도 달라집니다. 대수 효과를 비교할 때는 A를 매번 새로 시작하고 B에서 **항상 `python3 task.py workload`를 한 번만** 실행합니다. `goal1 → goal2 → goal3 → goal4` 순서로 독립 작업 4건을 자동 배정합니다. 4건이 모두 완료된 뒤 `python3 report.py`를 실행합니다.

| 조건 | 관측한 완료 건수 | 첫 상태부터 마지막 완료까지 | 가장 긴 로봇별 WAIT 합계 |
|---|---:|---:|---:|
| 2대, `cross 2`, 1번 보고 중단 | 2/2 | 65.1초 | 26.1초 |
| 4대, `cross 4` | 4/4 | 118.5초 | 79.4초 |
| 2대, `workload` | 4/4 | 68.1초 | 17.2초 |

위 표는 서로 다른 모의 시나리오의 실행 예입니다. 동일한 작업 네 건을 요청한 [대수별·속도별 측정 결과](PRACTICE.md#실제로-얻은-모의-실습-결과)와 [담당 로봇 CSV](example/workload.csv)를 대조하고 통로 하나를 공유할 때 대수에 비례해 처리량이 늘어나는지 토론합니다.

## 4. 기록 읽기와 문제 해결

`runs/시각-모드/` 아래에 그래프와 CSV가 남습니다. `view.py`와 `report.py`는 기본적으로 가장 최근 실행을 읽습니다. 예제는 수업에서 재생하기 좋도록 최초 대기 구간을 줄이고, 상태 변화 전후를 유지하며 약 0.5초 간격으로 추린 2대 실행 기록입니다.

- `states.csv`는 약 10Hz로 `t_s`, `unix_s`, 로봇·작업 ID, 상태, 구간 목표, 보고 좌표, yaw, `age_s`, 모의 실제 좌표, 통로 C의 참가자 번호를 기록합니다. 참가자 번호와 로봇 이름의 대응은 시작 시 `Added a robot named … with participant ID …`에 표시됩니다. 번호 순서는 고정되어 있지 않습니다.
- `IDLE`은 활성 작업 없음, `DRIVE`는 구간 목표 수행 중, `WAIT`는 활성 작업이 있지만 현재 주행 목표 없음, `GAP`은 모의 관측 누락, `CANCEL`은 이전 목표 취소 중입니다. **WAIT에는 구간 전환과 재계획도 포함됩니다.** 통로 때문에 대기했는지는 웹의 Locked / Waiting과 대조합니다.
- `tasks.csv`는 RMF가 보고한 작업 상태가 변경될 때 기록합니다. 처리량은 완료된 고유 작업 수를 첫 상태 수신부터 마지막 완료까지 걸린 분으로 나눕니다. 관측된 모든 작업이 완료됐을 때만 출력합니다. 모의 배터리와 실물 어댑터의 배터리 값은 모두 100%로 고정된 수업용 값입니다.
- `READY`가 나오지 않으면 코어 로그와 도메인에 중복된 플릿·통로 관리자가 있는지 확인합니다. B에서 `ros2 topic echo /fleet_states --once`와 `ros2 topic echo /mutex_group_states --once`로 확인할 수 있습니다.
- `rmf_adapter`를 찾지 못하면 시스템 Python과 `source ./env.bash`를 확인합니다. 이 실습의 [task.py](task.py)는 `/task_api_requests`와 `/task_api_responses`를 직접 사용합니다. `rmf_demos_tasks`는 설치하지 않아도 됩니다.

구현 참고 자료는 [Lyrical EasyFullControl Python 바인딩](https://github.com/open-rmf/rmf_ros2/tree/lyrical/rmf_fleet_adapter_python), [공식 어댑터 예제](https://github.com/open-rmf/rmf_demos/blob/lyrical/rmf_demos_fleet_adapter/rmf_demos_fleet_adapter/fleet_adapter.py), [공식 코어 실행 구성](https://github.com/open-rmf/rmf_demos/blob/lyrical/rmf_demos/launch/common.launch.xml)입니다.
