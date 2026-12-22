# 22강 실습 · Gazebo에서 터틀봇 네 대의 상태 공유와 통신 장애 재현

**1호기는 계속 움직이는데 2호기 화면에서는 왜 멈춰 보일까요?** [20강 경기장](../20-task-allocation/arena/arena_1216_final.yaml)에서 [21강의 기존 배정](../21-reassignment/README.md)으로 두 번 주행합니다. 첫 주행에서 잘못 받아들인 메시지를 찾고, 두 번째 주행에는 직접 고친 Python 함수를 적용합니다.

![출발점 H1~H4와 일방통행로가 표시된 기존 Gazebo 경기장](../21-reassignment/media/start.png)

## 1. 터미널 A에서 준비

팀당 Ubuntu 노트북 한 대에 Bash 터미널 A, B, C를 엽니다. 19~21강 Gazebo를 종료한 뒤 시작하세요. 라즈베리파이, 실물 브링업, RViz 초기 위치 지정, Docker, 3019 웹은 필요 없습니다.

**이미 받은 팀**은 `git status -sb`로 변경 사항과 현재 브랜치를 확인합니다. `feature/lesson19-open-rmf`에서 작업 중인 파일을 보존한 뒤 갱신하세요.

```bash
cd ~/waffle-mpx-lyrical
git status -sb
git pull --ff-only origin feature/lesson19-open-rmf
```

**처음 받는 팀**만 아래 명령으로 전체 저장소를 받습니다.

```bash
cd ~
git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
```

신규 PC는 [설치 가이드 2~4절](../19-open-rmf/INSTALL.md#2-ros-2-lyrical)의 ROS 2 Lyrical, Open-RMF, Gazebo Jetty를 준비하고 아래 패키지를 설치합니다. 21강을 마친 팀은 설치 검사를 바로 실행합니다.

```bash
sudo apt update
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup python3-numpy python3-pil python3-yaml python3-tk
```

**설치 검사**에는 통신 모듈 시험 13개가 포함됩니다. 이때는 로봇이 움직이지 않습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash check 61
```

| 팀 | 1팀 | 2팀 | 3팀 | 4팀 | 5팀 | 6팀 |
|---|---|---|---|---|---|---|
| 관제 및 상태 공유 도메인 | 61 | 62 | 63 | 64 | 65 | 66 |

이후 **모든 터미널의 61을 팀 번호에 맞게** 바꾸세요. 실행기가 `LOCALHOST`와 Fast DDS를 설정합니다. 각 노트북에서 Nav2는 1~4호기 순서대로 81, 82, 83, 84를 사용합니다.

## 2. 터미널 C에서 시작 코드 확인

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 22
```

첫 실행이면 `work/22.py`와 `work/22.json`이 생기고 **1/4**가 나옵니다. 기존 파일은 유지합니다. `교차 수신`에서 A의 9번이 몇 번 들어가는지 세어 보세요. 먼저 원본으로 주행합니다.

## 3. 첫 주행에서 송신과 수신 비교

### A에서 Gazebo, RMF, Nav2 네 세트 실행

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash start 61
```

`READY gazebo waffle1 waffle2 waffle3 waffle4`가 보일 때까지 기다립니다. A는 계속 켜 둡니다.

### B에서 시작 코드로 상태 공유

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash share 61 --starter
```

`READY V2V`와 `12개 수신 경로`를 확인하고 [한국어 상태판](http://localhost:3022/)을 여세요. 오른쪽 상단에서 `starter/22.py`를 확인합니다. 송신 1호기, 수신 2호기를 그대로 두고 자동 실험이 끝날 때까지 버튼을 누르지 마세요.

### C에서 네 대 출발

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash drive 61
```

지도·계획·제어·내비게이터가 네 줄 모두 `active`이고 액션 서버가 각 1개인지 확인하세요. 확인 후 같은 명령이 1→G1, 2→G3, 3→G2, 4→G4를 요청합니다. 3·4호기가 먼저 출발하고 1·2호기는 6초와 9초 뒤 요청합니다. **C가 끝난 뒤에도 A에서는 주행이 계속됩니다.**

### 상태판에서 확인할 장면

1호기가 주행을 시작해 4 cm 이상 움직이면 다음 실험이 한 번 자동으로 시작됩니다. 시간은 실험 시작 기준입니다.

| 경과 시간 | 1호기의 송신 조건 | 확인할 항목 |
|---|---|---|
| 0~3초 | 정상 | 12개 경로와 원본·수신 위치 |
| 3~8초 | 800 ms 지연 | 메시지는 도착하지만 마지막 채택 위치가 오래되는지 |
| 8~11초 | 정상 | 대기열에서 늦게 온 보고가 최신 위치를 덮어쓰는지 |
| 11~15초 | 4초간 미전송 | 1호기 열 세 칸, 미전송 수, 움직이는 숫자 원과 멈춘 점선 원 |
| 15~18초 | 정상 | 새 보고가 오면 위치가 다시 맞는지 |
| 18~21초 | 30 ms 뒤 같은 순번 재전송 | 중복 사본도 채택하는지 |
| 21~24초 | 매 세 번째 보고를 260 ms 늦게 전송 | 순번이 작은 보고가 뒤늦게 도착하면 어떻게 되는지 |
| 24~26초 | 좌표계 이름을 `odom`으로 변경 | 좌표계가 다른 보고를 채택하는지 |
| 26초 이후 | 정상 | 12개 경로가 모두 복구되는지 |

**읽는 법**　행은 받는 기체, 열은 보내는 기체입니다. 숫자 원은 원본 위치, 점선 원은 선택한 수신기가 마지막으로 채택한 위치입니다. 주황색 선은 두 위치의 차이를 나타냅니다.

- **지연**은 마지막 메시지의 수신 시각에서 생성 시각을 뺀 값입니다. **위치 나이**는 현재 시각에서 마지막으로 채택한 보고의 생성 시각을 뺀 값입니다.
- `STALE`은 채택한 위치가 없거나 나이가 500 ms를 넘은 상태입니다. 수신 자체가 1.2초 이상 없으면 `GAP`이 우선합니다. 끊겨도 마지막 위치를 유지합니다.
- `WAIT`는 주행 대기입니다. 통신 실험은 V2V 상태 토픽에만 적용합니다. RMF와 Nav2 제어, 센서, Wi-Fi 설정은 그대로 유지됩니다.

### C에서 첫 기록 저장 후 종료

A에 `TASK ... completed`가 네 번 나오고 네 대가 `IDLE`이 되면 **B에서 Ctrl+C, 이어서 A에서 Ctrl+C**를 누릅니다. C는 두 회차를 비교할 때까지 닫지 마세요.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
FIRST=$(ls -1d "$PWD"/runs/*/ | sort | tail -n 1)
python3 report.py "$FIRST"
```

## 4. C에서 수신 코드 수정 및 같은 기록 재시험

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
nano work/22.py
```

`solve(packets)`의 TODO를 수정하세요. 한 행은 `[기체명, 순번, 지연_ms, 좌표계]`입니다.

1. 좌표계가 `map`이고 지연이 0~500 ms인 행만 후보에 남깁니다. 양 끝값을 포함합니다.
2. 기체별로 마지막에 **채택한** 순번을 기억합니다. 새 순번이 더 큰 경우만 채택합니다. 거절한 행은 기록을 바꾸지 않습니다.
3. 채택할 때마다 `[기체명, 순번]`을 입력 순서대로 결과에 추가합니다. A의 9번과 B의 9번은 독립적으로 처리합니다.

Ctrl+O → Enter → Ctrl+X로 저장합니다. `work/22.json`에서도 한 행의 지연을 500과 501로 바꿔 경계값을 비교하세요.

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 22
cd ../22-v2v
python3 report.py --replay "$FIRST"
```

기본 시험 **4/4**와 `results/22.html`을 확인합니다. `--replay`는 첫 주행의 동일한 패킷을 시작 코드와 내 코드에 넣습니다. 중복 사본, 역순 도착, 좌표계 오류의 채택 수를 비교하세요. Gazebo를 켜지 않고 여러 번 수정할 수 있습니다.

## 5. 수정 코드로 두 번째 주행

첫 주행과 같은 순서로 진행하되 **B에서 `--starter`를 뺍니다.** 실행 중에 코드를 바꿨다면 B를 다시 시작해야 반영됩니다.

**터미널 A**에서 `READY gazebo`를 기다립니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash start 61
```

**터미널 B**에서 `READY V2V`를 기다립니다. 상태판 상단이 `work/22.py`와 `4/4`인지 확인합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash share 61
```

**터미널 C**에서 한 번만 요청합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
bash run.bash drive 61
```

**추가 실험**　자동 실험 후 송신 3호기, 수신 2호기를 고르세요. 수동 실험을 4초로 설정해 ‘끊김’을 누르고 몇 개 경로가 영향을 받는지 확인합니다. ‘즉시 복구’와 자동 복구를 비교합니다. 지연도 200 ms와 800 ms로 바꿔 시험합니다. 주행 시작부터 수동으로 설정하려면 B에서 `bash run.bash share 61 --manual`을 씁니다.

네 대 도착과 통신 복구를 확인하고 B → A 순으로 종료합니다. **C**에서 비교합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
SECOND=$(ls -1d "$PWD"/runs/*/ | sort | tail -n 1)
python3 report.py "$FIRST" "$SECOND"
```

**완료 기준**　수신 12/12, 끊김 이후 세 수신기 정상 복구, 수정 후 중복 사본·역순 도착·좌표계 오류의 잘못된 채택 0건, RMF 도착 4/4를 확인합니다. `관측 없음`은 해당 실험을 다시 해야 한다는 뜻입니다. 주행마다 메시지 수가 달라질 수 있어 코드 차이는 `--replay`로 비교합니다.

## 6. 기록 및 문제 해결

- `python3 report.py`는 최신 회차를 읽습니다. C를 닫았다면 `ls -d runs/*/`로 찾은 폴더 경로를 직접 지정합니다. 각 폴더는 B의 `V2V LOG`에 표시됩니다.
- `packets.csv`는 수신기별 채택·거절을 기록합니다. `receiver=*`는 보내지 못한 원본 한 건입니다. `events.csv`는 조건 변경과 상태 전이, `samples.csv`는 위치 차이, `session.json`은 연결된 Gazebo 회차를 담습니다.
- **제출**은 `work/22.py`, `results/22.json`, 두 회차의 요약, 1호기가 이동하는 동안 2호기가 기억한 위치와 실제 위치가 가장 많이 벌어진 시점과 이유입니다. `STALE`과 `GAP`을 구분해 설명하세요.
- **이미 실행 중**이면 같은 노트북의 기존 A·B 창을 확인하세요. 주행은 회차당 한 번만 요청할 수 있습니다. **정상 12/12가 안 보이면** A와 B의 팀 번호, A의 `READY gazebo`, B의 `READY V2V`를 확인합니다.
- **통신 구조**는 [share.py](share.py)와 [protocol.py](protocol.py)에서 확인합니다. 로봇마다 별도 ROS 2 노드가 자기 `/odom`을 바탕으로 상태를 약 10 Hz로 발행하고 다른 세 대를 구독합니다. 네 노드는 한 PC의 같은 프로세스에서 동작합니다. V2V 메시지의 시간은 공통 단조 시계 기준 ms입니다. 이 가상 경기장에서는 `map`과 `odom`의 원점과 방향이 같습니다.
- **코드 연결**은 수신 경로마다 마지막 채택 순번을 담은 기준 행과 새 메시지를 `solve`에 전달하는 방식입니다. 첫 수신에는 새 행만 전달합니다. 위치 판정이 바뀌어도 원본 주행은 유지됩니다.

**선택 · 터미널 D**에서 B가 실행되는 동안 아래 토픽의 발행자 1개와 구독자 3개를 확인합니다. 다른 기체는 `waffle1`을 바꿉니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/22-v2v
source ../19-open-rmf/env.bash
unset ROS_LOCALHOST_ONLY
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=61
ros2 topic info /lesson22/waffle1/state --no-daemon --spin-time 2
ros2 topic echo /lesson22/waffle1/state --once
```
