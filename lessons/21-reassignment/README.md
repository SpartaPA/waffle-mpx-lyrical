# 21강 실습 · 터틀봇 네 대의 부하 분산과 재배정

[코드 과제](../physical-ai/guides/21.md) · [실물 네 대 준비](HARDWARE.md) · [두 회차 비교 영상](media/compare.mp4) · [기존 배정 원본](media/keep.mp4) · [재배정 원본](media/student.mp4)

**목표** · 20강의 [arena_1216_final](../20-task-allocation/arena/arena_1216_final.yaml)에서 네 대가 G1~G4에 한 번씩 도착해야 합니다. 직접 수정한 함수로 **보내기 전** J17 담당자를 결정하세요. 첫 회차에는 원래 배정을 유지하고 두 번째에는 내 코드를 적용합니다. 어느 쪽에서 마지막 로봇이 빨리 도착하는지 측정합니다.

![Gazebo 출발 위치와 경기장 일방통행 화살표](media/start.png)

| 기호 | 이름 | 출발점 | 처음 맡은 주문 | 예상 잔여 작업 | 가상 / 실물 도메인 |
|---|---|---|---|---:|---|
| A | waffle1 | H1 | J17 → G1 | 6초 | 81 / 51 |
| B | waffle2 | H2 | J19 → G3 | 9초 | 82 / 52 |
| C | waffle3 | H3 | J18 → G2 | 0초 | 83 / 53 |
| D | waffle4 | H4 | J20 → G4 | 0초 | 84 / 54 |

J17 담당자가 바뀌면 새 담당자의 원래 주문을 A가 받습니다. **이미 전송한 작업을 중간에 넘기지 않습니다.** 화물은 가정하고 주행만 합니다. 남은 시간과 인계 시간은 요청을 늦춰 모사합니다. [mission.py](mission.py)가 수강생의 배정 결과를 [task.py](../19-open-rmf/task.py)의 `--robot` 지정 요청으로 보냅니다. Open-RMF가 작업을 관리하고 어댑터가 각 로봇의 Nav2에 구간 목표를 보냅니다. 이 실습의 비용식은 RMF 내장 입찰식을 바꾸지 않습니다.

## 1. 터미널 A에서 준비

실물과 연결하지 않은 Ubuntu 그래픽 세션에서 새 Bash 터미널 A, B, C를 엽니다. A는 실행기, B는 요청과 기록, C는 코드 편집에 씁니다. 처음 받는 경우만 실행합니다.

```bash
cd ~
git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
```

이미 20강을 받은 경우 `cd ~/waffle-mpx-lyrical`에서 `git status -sb`를 확인하세요. 변경이 없는 `feature/lesson19-open-rmf` 브랜치에서 `git pull --ff-only origin feature/lesson19-open-rmf`로 갱신합니다. 다른 경로에 설치했다면 모든 터미널에서 경로를 맞춥니다.

신규 PC는 [ROS 2 Lyrical, Open-RMF, Gazebo Jetty, Docker와 웹](../19-open-rmf/INSTALL.md)과 [20강 Nav2 설치](../20-task-allocation/PRACTICE.md#1-터미널-a에서-저장소와-환경-준비)를 마치세요. Python과 PyYAML만 있는 PC도 2, 5단계의 계획과 저장 로그를 확인할 수 있습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/21-reassignment
bash ../20-task-allocation/check_setup.bash
```

## 2. 터미널 C에서 Python 함수 수정과 계획 확인

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 21
nano work/21.py
```

`solve(queue, handoff)`에서 각 행의 남은 시간과 새 이동 시간을 합칩니다. 기존 담당자 A를 바꾸는 후보에만 인계 시간을 한 번 더합니다. 완료 시각이 같으면 A, 그다음에는 이름순입니다. `nano`에서는 Ctrl+O, Enter, Ctrl+X로 저장하고 닫습니다.

```bash
python3 lab.py 21
xdg-open results/21.html
```

4개 시험을 모두 통과한 뒤 아래 계획을 비교합니다. 시험 입력은 작은 정수 예제이고 경기장은 [일방통행 그래프](../20-task-allocation/arena/graph.yaml)의 거리로 시간을 계산합니다. 예측 속도 0.185 m/s는 계산에만 사용합니다.

```bash
cd ../21-reassignment
python3 mission.py keep
python3 mission.py student
python3 mission.py student --handoff 33
python3 mission.py student --handoff 34
```

`--send`가 없으면 계획만 출력합니다. 33초와 34초에서 담당자가 달라지는 이유를 계산해 보세요. `--handoff`는 0~60 사이의 정수입니다. 실제 두 회차는 모두 기본값 3초로 실행합니다. `work/21.json`은 작은 시험의 추가 입력이고 경기장 설정은 `mission.py`가 만듭니다.

## 3. Gazebo 첫 회차

**A** · 아래 61은 관제 도메인입니다. 1~6팀은 순서대로 61~66을 쓰고 B에도 동일하게 입력하세요. 한 PC에서 한 팀만 실행합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/21-reassignment
bash ../20-task-allocation/gazebo.bash 61
```

`READY gazebo waffle1 waffle2 waffle3 waffle4`가 나올 때까지 기다립니다. A에 표시된 `LOG` 다음의 **절대 경로만** 복사합니다. [한국어 웹](http://localhost:3019/)과 [작업 목록](http://localhost:3000/tasks)은 관찰용입니다. 교차 주행, 자동 배정, 복귀 버튼을 누르면 다른 주문까지 기록됩니다.

**B** · 이 터미널은 비교가 끝날 때까지 유지합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/21-reassignment
source ../19-open-rmf/env.bash
unset ROS_LOCALHOST_ONLY WAFFLE_NAME
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=61
python3 ../20-task-allocation/check_nav2.py
```

81~84번이 모두 active이고 각 `/navigate_to_pose` 서버가 1개인지 확인합니다. 한 대라도 누락되면 전송하지 마세요. 아래 첫 줄의 입력 대기 상태에서 A의 경로를 붙여넣고 Enter를 누르세요.

```bash
read -r -p "첫 LOG 경로 > " FIRST
python3 mission.py keep --run "$FIRST" --send gazebo
```

`접수`는 주행 완료와 다릅니다. A에서 네 건 모두 `completed`가 뜨고 네 대가 정지하면 B에서 `python3 ../19-open-rmf/report.py "$FIRST"`로 4/4를 확인합니다. A에서 Ctrl+C를 한 번 누르고 종료를 기다립니다.

## 4. 같은 위치에서 두 번째 회차

**A** · `bash ../20-task-allocation/gazebo.bash 61`을 다시 실행합니다. 첫 회차와 동일한 팀 번호를 씁니다. READY 이후 **새 LOG**를 복사합니다.

**B** · Nav2 네 대가 준비됐는지 다시 확인합니다.

```bash
python3 ../20-task-allocation/check_nav2.py
```

```bash
read -r -p "두 번째 LOG 경로 > " SECOND
python3 mission.py student --run "$SECOND" --send gazebo
```

두 번째도 네 건 완료와 정지를 확인한 뒤 A를 Ctrl+C로 종료합니다. 전송이 끊겼을 때 이미 보낸 작업은 계속될 수 있습니다. 상태를 먼저 확인하고 같은 회차를 덮어쓰지 마세요.

## 5. B에서 두 기록 비교

```bash
python3 results.py "$FIRST" "$SECOND"
```

수업용 녹화 기록을 먼저 검산하려면 아래 명령을 사용합니다. GitHub에서 영상이 보이지 않으면 `media/compare.mp4`를 로컬에서 엽니다. 2배속이며 먼저 끝난 화면은 멈춰 있습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/21-reassignment
python3 results.py example/keep example/student
```

| 기록 | 확인할 내용 |
|---|---|
| mission.json, sent.jsonl | J17~J20의 예정 시각과 실제 전송 시각, 담당자, RMF 작업 ID |
| tasks.csv | 작업 ID별 완료 시각에서 이번 실험 시작 시각을 뺀 값. 네 값의 최댓값이 마지막 완료 시간 |
| states.csv | 첫 완료와 마지막 완료의 차이는 완료 시각의 범위입니다. WAIT는 기체별 대기 구간을 합산하므로 경과 시간과 더하지 않습니다. |
| nav2.csv | 도메인별 구간 요청과 응답. 주문 4건에 구간 요청은 4건보다 많을 수 있습니다. |

`report.py`는 첫 작업 이벤트부터, `results.py`는 요청 준비 시점의 상태 표본부터 잽니다. 두 회차의 마지막 완료 시간과 편차는 `results.py`끼리 비교하세요. 최소 중심 간격은 로그에 찍힌 좌표끼리의 거리입니다. 차체 표면의 여유나 무충돌을 보장하지 않습니다.

**제출** · 수정한 `work/21.py`, 시험 결과, 두 LOG 경로와 비교 출력, 마지막 완료 시간이 달라진 이유를 제출하세요. 담당자를 바꾸는 경계값과 예상보다 오래 걸린 구간 한 곳을 로그로 설명하세요. 실물은 [별도 순서표](HARDWARE.md)를 따라 같은 두 회차를 측정합니다.

| 증상 | 조치 |
|---|---|
| `work/21.py`가 없거나 기본 시험 실패 | 같은 저장소의 `lessons/physical-ai`에서 2단계를 다시 확인합니다. |
| 이미 실행 중인 웹 또는 다른 지도가 보임 | 본인 PC의 이전 실행기부터 정상 종료합니다. [20강 문제 해결](../20-task-allocation/README.md#종료와-문제-해결)을 참고하세요. |
| LOG 오류, 위치 지연, FLEET STOP | 현재 A가 출력한 경로, B의 도메인, 각 기체 위치와 통신 상태를 확인합니다. 추가 요청을 멈춥니다. |
| 이미 존재하는 mission.json, 네 건 미완료 | 기존 작업의 완료와 정지를 확인합니다. 잠금 파일을 지우지 말고 새 회차로 시작합니다. |
| 다른 담당자가 나옴 | 시험용 입력과 경기장 입력, 인계 초, A의 인계 비용, 그래프가 같은지 차례로 확인합니다. |
