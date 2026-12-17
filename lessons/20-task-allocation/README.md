# 20강 · Waffle 네 대에 작업 배정하기

[Python 실습](../physical-ai/guides/20.md) · [실습지 2쪽](../physical-ai/worksheets.pdf#page=2)

## 1. 저장소 받기

팀당 Ubuntu 노트북 한 대, Bash 터미널 두 개와 브라우저를 준비하세요. ROS 2 토픽을 따로 보려면 터미널 C도 엽니다. **여기서는 로봇 네 대가 모두 가상입니다.** Pi, 실물 브링업, Nav2, RViz 초기 위치 지정, Isaac Sim, 저장소 전체 빌드는 필요 없습니다.

### 처음 받는 팀

Gazebo가 차체 메시 파일을 읽으므로 저장소 전체를 받으세요. Git을 이미 설치했다면 앞의 두 줄은 건너뜁니다.

```bash
sudo apt update
sudo apt install git
mkdir -p ~/waffle_mpx
git clone --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle_mpx/src
```

### 이미 받은 팀

기존 저장소에서 `git status`로 수정 중인 파일을 확인하고 보존한 뒤 진행하세요. 이미 해당 브랜치에 있다면 저장소 루트에서 `git pull --ff-only`로 업데이트합니다.

```bash
cd ~/waffle_mpx/src
git status --short --branch
git fetch origin
git switch feature/lesson19-open-rmf && git pull --ff-only origin feature/lesson19-open-rmf
```

이후 모든 예시는 저장소 루트가 `~/waffle_mpx/src`일 때의 명령입니다. 홈에 `waffle-mpx-lyrical`로 받았다면 각 `cd`의 `~/waffle_mpx/src` 부분을 `~/waffle-mpx-lyrical`로 바꾸세요.

| 폴더 | 용도 |
|---|---|
| [lessons/physical-ai](../physical-ai/README.md) | `python3 lab.py 20`으로 시작하고 `work/20.py`의 비용 계산 수정 |
| [lessons/19-open-rmf](../19-open-rmf/README.md) | 공통 시뮬레이터, 작업 요청, 로그, 웹 화면 |
| [lessons/20-task-allocation](./README.md) | 이 안내서와 [두 회차 비교 도구](compare.py) |

## 2. 설치와 실습 전 점검

**처음 설치할 때** [Ubuntu 버전 확인과 ROS 2 Lyrical](../19-open-rmf/INSTALL.md#2-ros-2-lyrical) → [Open-RMF](../19-open-rmf/INSTALL.md#3-open-rmf) → [Gazebo Jetty](../19-open-rmf/INSTALL.md#4-gazebo-jetty) → [Docker와 웹](../19-open-rmf/INSTALL.md#5-docker와-웹) 순서로 설치합니다. 각 링크에 Ubuntu 버전별 명령이 있습니다. Docker 그룹을 변경했다면 로그아웃 후 다시 로그인하세요.

실습 전에 웹 이미지를 미리 받고 설치 상태를 확인하세요. 이 단계는 주행을 시작하지 않습니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml pull
bash check_setup.bash full
```

마지막에 `[full] 설치 항목 확인 완료`가 나오면 준비 끝입니다. `[점검 필요]`가 있으면 해당 항목을 [설치 문제 해결](../19-open-rmf/INSTALL.md#8-설치-문제-해결)에서 확인하세요. 웹이나 그래픽 환경을 쓸 수 없는 경우 [8절의 다른 실행 방법](#8-다른-실행-방법)으로 진행할 수 있습니다.

## 3. 터미널 A에서 시뮬레이션 켜기

기본 도메인은 19입니다. 강사가 팀별 번호를 지정했다면 먼저 [팀별 도메인 설정](#여섯-팀이-같은-강의실에서-실습할-때)을 적용하세요.

그래픽 데스크톱에서 새 터미널을 열고 아래를 실행합니다. 실습 중에는 **A를 켜 둡니다.**

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
bash gazebo.bash 4
```

[실행 스크립트](../19-open-rmf/gazebo.bash)의 `4`는 로봇 대수입니다. [demo.py](../19-open-rmf/demo.py)가 두 웹 컨테이너, Gazebo 월드, [RMF 관제 노드](../19-open-rmf/core.launch.py), [로봇 네 대의 어댑터](../19-open-rmf/fleet.py)를 시작합니다. 이때 `ros2 launch`나 웹 서버를 따로 실행하면 중복됩니다.

**시작 직후 나오는 ‘READY gazebo 표시 후 …’는 안내 문구입니다.** 아래처럼 네 대 이름이 모두 나온 뒤에 작업을 보내세요. `LOG` 옆에 찍히는 경로가 이 회차의 저장 폴더입니다.

```text
READY gazebo waffle1 waffle2 waffle3 waffle4
```

![Gazebo에서 보는 가상 Waffle 네 대와 공용 통로](../19-open-rmf/web/gazebo.png)

같은 노트북에서 다음 페이지를 엽니다. [한국어 관제](http://localhost:3019/) 왼쪽 위에 **19강**이 표시되는 것은 정상입니다. 네 대가 각 출발점에 있고 `누적 완료 0/0`인지 확인하세요.

| 화면 | 볼 항목 |
|---|---|
| [한국어 관제 3019](http://localhost:3019/) | 주행 지도, 통로 C, 각 로봇의 이동·대기 상태, 누적 완료 |
| [Open-RMF Web · Robots](http://localhost:3000/robots) | `waffle1`~`waffle4`, `Mutex Groups`의 C 점유자와 대기자 |
| [Open-RMF Web · Tasks](http://localhost:3000/tasks) | 작업 ID, 담당 로봇, 진행 상태. `Destination`이 `n/a`이면 7절에서 기록으로 확인 |
| [API 문서](http://localhost:8000/docs) | 공식 웹 연결이 안 될 때 API 서버 응답 확인 |

## 4. 터미널 B에서 작업 보내기

같은 노트북에서 **새 터미널 B**를 열고 아래 환경을 불러옵니다. B를 새로 열 때마다 이 설정을 먼저 실행하세요.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=19 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

**각 회차에 명령과 버튼 중 하나만 사용합니다.** [한국어 화면의 버튼](../19-open-rmf/classroom.py)도 같은 [task.py](../19-open-rmf/task.py)를 호출합니다. 아래 두 회차 사이에는 A를 종료하고 다시 켭니다.

| 회차 | B에서 실행할 명령 | 웹에서 대신 누를 버튼 | 요청 내용 |
|---|---|---|---|
| 1회차 | `python3 task.py cross 4` | 교차 주행 시작 | `waffleN`에 `homeN → goalN` 지정, 총 네 건 |
| 2회차 | `python3 task.py workload` | 자동 배정 | `goal1`~`goal4` 각각 한 건, 담당자는 미지정 |

**지금은 1회차만** 실행하세요.

```bash
python3 task.py cross 4
```

`queued`는 접수된 상태입니다. 작업이 진행되는 동안 지도에서 **통로를 쓰는 로봇**과 **배정받고 기다리는 로봇**을 각각 찾으세요.

![1회차 진행 중. 2호기가 통로 C를 점유하고 4호기가 배정 후 대기하는 순간](images/cross.png)

위 예시에서 2호기는 통로 C를 점유하고 4호기는 작업을 배정받은 채 기다립니다. 1·3호기는 이미 목적지에 도착해 누적 완료가 2/4입니다. **배정 후 대기**와 작업이 끝난 **대기 중**을 구분하세요.

## 5. 터미널 C에서 ROS 2 상태 확인하기

**선택 사항입니다.** 1회차가 진행되는 동안 새 터미널 C를 열고 아래를 실행합니다. 종료 후에는 토픽이 사라지므로 A를 켜 둡니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=19 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
ros2 topic list --no-daemon --spin-time 2
ros2 topic echo --no-daemon --spin-time 2 /fleet_states rmf_fleet_msgs/msg/FleetState --once --field name
```

마지막 명령에 `waffle`이 나오면 플릿 상태 메시지를 받은 것입니다. 아래 표의 각 토픽을 찾아보세요.

| 토픽 | 읽을 내용 |
|---|---|
| `/task_api_requests`, `/task_api_responses` | 작업 요청과 접수 응답 |
| `/task_state_update` | 작업 ID, 담당자와 상태 변화 |
| `/fleet_states` | 플릿 이름과 로봇별 위치·상태 |
| `/mutex_group_states` | 공용 통로 C를 사용하도록 지정된 참가자 |

로봇별 위치를 한 번 더 보려면 다음 명령을 실행합니다.

```bash
ros2 topic echo --no-daemon --spin-time 2 /fleet_states rmf_fleet_msgs/msg/FleetState --once --field robots
```

`--once`는 메시지 하나를 받은 후 끝납니다. 메시지가 오지 않으면 **C에서만 Ctrl+C**로 중단하고 9절을 확인하세요. 작업 요청이나 상태 변화는 짧은 순간에 지나갈 수 있으므로 완료된 작업은 기록으로 확인합니다.

## 6. 출발점을 초기화하고 자동 배정하기

### 1회차 저장과 종료

1. 한국어 화면의 **누적 완료 4/4**를 기다립니다. B에서 다음 명령을 실행합니다.

```bash
python3 report.py
```

2. `completed: 4/4`를 확인하고 **첫 줄의 폴더 경로**를 기록합니다. `tasks.csv`와 `states.csv`는 자동 저장됩니다.
3. **터미널 A에서 Ctrl+C를 한 번** 누릅니다. `모의 실습을 종료했습니다.` 뒤에 셸 입력 줄이 다시 나올 때까지 기다리세요. B와 C는 열어 둡니다.

**두 회차를 분리하는 이유**는 A를 새로 시작해야 각자 출발 위치에서 시작하고 기록 폴더가 나뉘기 때문입니다. 같은 실행에서 **출발점 복귀**를 누르면 복귀 작업 네 건도 누적됩니다.

### 2회차 시작

**A**에서 다시 실행합니다.

```bash
bash gazebo.bash 4
```

`READY gazebo waffle1 waffle2 waffle3 waffle4`가 나오면 [한국어 관제](http://localhost:3019/)를 새로 고칩니다. 출발점과 누적 완료 0/0을 확인하고 **B**에서 다음 한 줄을 실행하거나 웹에서 **자동 배정**을 한 번 누르세요.

```bash
python3 task.py workload
```

`workload`(워크로드)는 `goal1`부터 `goal4`까지 네 건을 요청합니다. `--robot`을 생략했으므로 로봇 번호를 지정하지 않습니다. 작업이 순차적으로 접수되므로 잠시 0/0으로 보여도 재전송하지 마세요.

![자동 배정 네 건을 마친 관제 화면. 목적지 1에 4호기가 도착](images/auto.png)

그림에서 오른쪽 위 **목적지 1**에 서 있는 번호를 읽어 보세요. 도착한 로봇이 4호기입니다. 실행할 때마다 배정 결과가 같을 필요는 없습니다.

누적 완료 **4/4**가 되면 **B**에서 `python3 report.py`를 실행해 두 번째 경로를 적습니다. **A에서 Ctrl+C**로 종료하고 셸 입력 줄을 확인하세요. 비교는 종료한 뒤에도 가능합니다.

## 7. 두 회차 비교하기

**B**에서 아래 두 줄을 실행합니다. [compare.py](compare.py)는 기본적으로 `19-open-rmf/runs`의 가장 최근 **Gazebo 두 회차**를 시간순으로 읽습니다. 두 폴더가 1회차, 2회차의 기록과 같은지 확인하세요.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
python3 ../20-task-allocation/compare.py
```

다른 실행 기록이 섞였다면 아래 명령을 한 줄씩 실행하면서 각 회차에 적어 둔 **폴더의 절대 경로**를 입력합니다. `LOG`라는 글자는 빼고 경로만 넣으세요.

```bash
read -r -p "지정 배정 LOG 폴더 > " CROSS
read -r -p "자동 배정 LOG 폴더 > " AUTO
python3 ../20-task-allocation/compare.py "$CROSS" "$AUTO"
```

저장된 기록은 `python3 compare.py example/cross example/auto`로 비교하세요.

## 8. 다른 실행 방법

### 한 건만 보내서 코드 읽기

두 회차 비교를 마친 뒤 새로 시작하세요. A에서 `bash gazebo.bash 4`를 실행하고, B에서 4절 환경을 불러온 뒤 `cd ~/waffle_mpx/src/lessons/19-open-rmf`로 돌아갑니다. 아래 두 명령 중 하나만 사용합니다. 같은 출발 조건으로 비교하려면 A를 재시작하고 나머지 한 줄을 실행합니다.

```bash
# 지정 배정
python3 task.py patrol goal1 --robot waffle1
```

```bash
# 자동 배정
python3 task.py patrol goal1
```

`patrol`(패트롤)은 방문할 지점을 차례로 도는 작업입니다. `goal1`은 목적지 이름이고 `--robot waffle1`이 담당 로봇을 정합니다. [task.py의 patrol 함수](../19-open-rmf/task.py)는 로봇이 지정되면 `robot_task_request`를, 생략되면 `dispatch_task_request`를 만듭니다. **작업을 보내는 코드**, **누가 맡을지 계획하는 어댑터와 디스패처**, **통로 사용을 조정하는 관제 노드**는 각각 역할이 다릅니다.

한 건을 마친 뒤 B에서 `python3 report.py`로 1/1을 확인하세요. 복귀를 연습할 때는 모든 로봇의 작업이 끝난 뒤 `python3 task.py home 4`를 사용합니다. 이 기록은 네 목적지 비교용 회차에서 제외하세요.

### 여섯 팀이 같은 강의실에서 실습할 때

기본 실행은 ROS 2 탐색 범위를 `LOCALHOST`로 지정해 한 노트북에서만 통신합니다. 각 팀이 다른 번호도 쓰고 싶다면 아래처럼 정할 수 있습니다. **팀 안의 네 가상 로봇과 A·B·C는 같은 번호**를 사용합니다.

| 팀 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| 선택할 ROS_DOMAIN_ID | 61 | 62 | 63 | 64 | 65 | 66 |

예를 들어 1팀은 A에서 `bash gazebo.bash 4` 대신 **두 회차 모두** 아래처럼 실행합니다. 기본 실행기는 자체 기본값 19를 쓰므로 `--domain`을 명시합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
python3 demo.py --robots 4 --gazebo --web --domain 61
```

B와 C에서는 4절과 5절의 `export ROS_DOMAIN_ID=19` 부분을 `export ROS_DOMAIN_ID=61`로 바꿉니다. 다른 팀도 세 터미널을 팀 번호표에 맞추세요. 웹 포트는 같으므로 노트북 한 대에 A는 하나만 켭니다. [실물 Waffle의 별도 도메인과 Nav2 연결](../19-open-rmf/NAV2.md)은 별도 실습입니다.

### Docker나 Gazebo를 쓸 수 없을 때

A에서 실행 중인 실습을 종료한 뒤 아래 세 줄을 먼저 실행하고 표에서 가능한 방법 **한 가지**를 선택하세요. B는 4절과 같은 설정을 사용합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

| 환경 | A에서 실행 | 작업과 관찰 |
|---|---|---|
| Docker 없이 Gazebo 사용 | `python3 demo.py --robots 4 --gazebo` | B에서 요청과 `python3 report.py` 실행 |
| Gazebo 없이 웹 사용 | `python3 demo.py --robots 4 --web` | 2D 모의 주행, `READY mock` 확인 후 한국어 관제 사용 |
| ROS 2와 Open-RMF만 사용 | `python3 demo.py --robots 4` | B에서 작업 전송, C에서 `python3 view.py`로 2D 관찰 가능 |
| 위치 보고 지연 실험 | `python3 demo.py --robots 4 --web --drop-once waffle1` | B에서 `python3 task.py cross 4`, C에서 `python3 view.py`로 보고 위치와 모의 위치 비교 |

`--drop-once`는 기본 모의 주행 전용입니다. `mock`으로 두 회차를 비교할 때는 7절에서 폴더 두 개를 직접 지정하세요. 로봇 대수를 비교하려면 새 실행마다 `--robots 2`와 `--robots 4`만 바꾸고 B에서 동일하게 `python3 task.py workload`를 사용합니다. [속도와 대수 변경 실험](../19-open-rmf/PRACTICE.md#6-튜닝)에서 한 조건씩 바꾸는 순서를 확인하세요.

### 저장된 20강 주행을 3배속으로 보기

ROS 2 없이도 [기록 재생용 Python 패키지](../19-open-rmf/INSTALL.md#6-기록-재생)와 그래픽 환경이 있으면 됩니다. 첫 창을 닫으면 다음 창이 열립니다. `--speed`는 재생 속도만 바꿉니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
bash check_setup.bash replay
python3 view.py --replay ../20-task-allocation/example/cross --speed 3
python3 view.py --replay ../20-task-allocation/example/auto --speed 3
```

## 9. 종료와 문제 해결

정상 종료는 **A에서 Ctrl+C 한 번**입니다. C의 별도 관찰 창을 닫고 브라우저 탭을 닫습니다. 실습 기록은 그대로 남습니다.

| 증상 | 확인할 순서 |
|---|---|
| `실습 웹이 이미 실행 중입니다` | [한국어 관제](http://localhost:3019/)가 열리면 기존 A를 사용합니다. 새 회차를 원하면 기존 A를 먼저 종료합니다. |
| `READY`가 없거나 Gazebo 창이 안 뜸 | 그래픽 데스크톱에서 `bash check_setup.bash full`을 실행하고 ROS 배포판, Gazebo, Docker 설정을 확인합니다. |
| 로봇이 안 보이거나 요청에 응답이 없음 | A의 관제 도메인과 B·C의 `echo "$ROS_DOMAIN_ID $ROS_AUTOMATIC_DISCOVERY_RANGE $RMW_IMPLEMENTATION"`을 대조합니다. 기본값은 `19 LOCALHOST rmw_fastrtps_cpp`입니다. 5절의 플릿 조회부터 확인합니다. |
| `queued` 이후 바로 움직이지 않음 | Tasks의 상태와 통로 C 점유자를 봅니다. 요청을 한 번 더 보내기 전에 기존 작업이 있는지 확인합니다. |
| 4/4가 안 되거나 8/8이 나옴 | 4건을 모두 마칠 때까지 기다립니다. 복귀나 중복 전송이 들어갔다면 A를 다시 시작하고 해당 회차만 재실행합니다. |
| 비교 도구에서 최근 두 회차를 찾지 못함 | A의 `LOG`에 찍힌 각 폴더에 `tasks.csv`와 `states.csv`가 있는지 확인하고 7절의 경로 지정 방식을 사용합니다. |

**기존 A를 종료했는데 웹 컨테이너만 남았을 때**는 아래 명령으로 이 실습의 컨테이너를 확인합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml ps --all
```

다른 팀원이 사용 중인 세션이 없고 남은 항목이 본인 실습의 `waffle-lesson19`라면 다음 명령으로 정리한 뒤 3절부터 시작합니다. 별도 도메인을 썼다면 숫자를 맞추세요.

```bash
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml down
```
