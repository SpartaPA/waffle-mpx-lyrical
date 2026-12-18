# 21강 실기체 · Waffle 네 대와 관제 노트북 한 대

[Gazebo와 코드 실습](README.md)을 먼저 마치세요. 이 절차는 **실물 Nav2 설정 생성까지 확인**했습니다. 현장 주행과 안전 정지는 기체별로 확인해야 합니다. 각 Pi는 센서와 모터를 연결하고, 관제 노트북이 Nav2 네 세트와 RMF를 실행합니다. Gazebo는 종료합니다. 실물의 29, 51~54번을 여러 팀이 재사용하려면 팀별 네트워크가 격리되어야 합니다. 같은 네트워크에서 중복 실행하지 마세요.

**실행 전** · 한 사람이 정지 장치를 담당하고 주행 구역을 비웁니다. 팔을 접고 빈 차체로 시험합니다. 기체 식별, 센서, 배터리, 저속 정지, 지도 정렬, 단독 주행 중 하나라도 확인하지 못했다면 네 대 동시 주행을 보류합니다. 속도 제한과 소프트웨어 검사만으로 충돌 방지를 보장할 수 없습니다. [Nav2 충돌 감시의 역할과 한계](https://docs.nav2.org/rolling/configuration_and_development/configuration_guide/core_servers/collision_monitor/configuring_collision_monitor_node/)를 확인하세요.

## 1. 준비와 번호

[실물 장비 설치](../19-open-rmf/INSTALL.md#7-실물-장비)와 [기체별 번호 설정](../19-open-rmf/NAV2.md)을 마칩니다. 각 Pi와 관제 PC에서 같은 브랜치를 사용합니다. 번호 모듈을 찾지 못하면 해당 장치의 워크스페이스에서 `colcon build --symlink-install --packages-select turtlebot3_manipulation_bringup`으로 다시 빌드하고 새 터미널을 여세요.

**경로 확인** · Pi는 `~/waffle_mpx/src`, 관제 노트북은 20강에서 사용한 `~/waffle-mpx-lyrical`을 기준으로 합니다. 두 곳 모두 `feature/lesson19-open-rmf` 브랜치를 사용합니다. 노트북도 이미 `~/waffle_mpx/src`에서 실습 브랜치를 빌드했다면 이후 노트북의 경로만 그 위치로 바꾸세요. 다른 작업이 있는 폴더를 덮어쓰지 않습니다.

**노트북에서 한 번만** · 20강 시뮬레이션 폴더에 아직 설치 공간이 없을 때 실행합니다. 앞의 실물 장비 설치에서 노트북용 Nav2와 RViz가 준비되어 있어야 합니다. Pi에서는 장치 드라이버까지 포함한 실물 설치 절차를 따르세요.

```bash
cd ~/waffle-mpx-lyrical
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install --paths turtlebot3_manipulation_bringup --packages-select turtlebot3_manipulation_bringup
source tools/waffle_env.bash rmf
```

마지막 줄에 `rmf`와 `ROS_DOMAIN_ID=29`가 표시되면 새 터미널을 엽니다.

| 기체 | 실물 도메인 | H 출발 위치 (x, y) m | 전방 | 단독 확인 목적지 (x, y) m |
|---|---:|---|---|---|
| waffle1 | 51 | H1 (0.260, 2.440) | 동쪽 +x | G1 (1.678, 1.141) |
| waffle2 | 52 | H2 (3.878, 2.590) | 서쪽 −x | G2 (1.680, 2.360) |
| waffle3 | 53 | H3 (0.260, 0.471) | 동쪽 +x | G3 (2.458, 0.701) |
| waffle4 | 54 | H4 (3.878, 0.621) | 서쪽 −x | G4 (2.460, 1.920) |

![위에서 내려다본 가제보 배치](media/start.png)

지도 해상도는 셀당 0.025 m이고 원점은 (−0.431, −0.782, 0)입니다. **H·G와 회전점은 수업용으로 정한 좌표**입니다. PGM과 YAML에 실측 정차 위치가 들어 있지 않습니다. 실제 기체를 놓기 전 RViz에서 모든 경로를 확인하세요. 위쪽과 아래쪽 개구부 폭은 지도상 약 0.675 m, 0.650 m입니다. 차체와 팔의 실제 외곽, 회전 공간과 정지 오차를 현장에서 확인합니다.

## 2. Pi 네 대에서 각각 브링업

각 Pi에서 자기 번호로 바꿔 한 번 실행합니다. 포트는 장비에 맞춥니다.

```bash
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1 &&
ros2 launch turtlebot3_manipulation_bringup robot.launch.py mode:=hardware robot_name:="$WAFFLE_NAME" \
  opencr_port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
```

## 3. 관제 PC에서 Nav2 네 개와 RViz

먼저 네 설정만 점검합니다. 이 명령은 주행 요청을 보내지 않습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/20-task-allocation
for n in 1 2 3 4; do bash real_nav2.bash "waffle$n" --check || break; done
```

아래 명령은 **별도 터미널 네 개에서 각자 한 줄씩** 실행합니다. 처음에는 1호기만 시작하고 위치와 단독 경로를 확인한 뒤 나머지를 추가합니다.

```bash
bash ~/waffle-mpx-lyrical/lessons/20-task-allocation/real_nav2.bash waffle1
bash ~/waffle-mpx-lyrical/lessons/20-task-allocation/real_nav2.bash waffle2
bash ~/waffle-mpx-lyrical/lessons/20-task-allocation/real_nav2.bash waffle3
bash ~/waffle-mpx-lyrical/lessons/20-task-allocation/real_nav2.bash waffle4
```

[실물 실행기](../20-task-allocation/real_nav2.bash)는 실제 라이다·AMCL과 기존 충돌 감시 설정을 사용합니다. 20강 경기장의 짧은 구간을 위해 직진 명령 상한 0.12 m/s, 회전 명령 상한 0.55 rad/s, 위치 허용 오차 0.045 m를 초기 설정으로 적용합니다. 실제 정지 능력과 도착 정확도는 현장에서 측정해야 합니다.

RViz는 별도 창에서 한 대씩 확인할 수 있습니다. 기체 번호를 바꿀 때마다 이전 RViz를 닫고 해당 기체 환경을 다시 불러오세요.

```bash
source ~/waffle-mpx-lyrical/tools/waffle_env.bash waffle1 &&
rviz2 -d "$(ros2 pkg prefix --share nav2_bringup)/rviz/nav2_default_view.rviz"
```

Fixed Frame을 `map`으로 두고 [2D Pose Estimate](https://docs.nav2.org/rolling/getting_started/quickstart/quickstart/)로 실물 위치를 찍은 채 로봇 전방으로 드래그합니다. **Nav2 Goal**은 이동 명령입니다. 레이저 스캔과 벽, 기체 방향을 확인하세요. 해당 도메인에서 `ros2 lifecycle get /bt_navigator`가 active이고 `ros2 action info /navigate_to_pose`의 서버가 한 개인지 확인합니다.

## 4. 관제 연결과 현장 검사

시뮬레이터는 먼저 종료합니다. 관제 PC의 새 터미널 A·B·C 모두 다음 두 줄로 관제 도메인 29를 설정합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/19-open-rmf
source ../../tools/waffle_env.bash rmf
```

**B에서 먼저 읽기 전용 검사**를 실행합니다. 1호기만 준비됐다면 `--names waffle1`로 줄입니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph ../20-task-allocation/arena/graph.yaml
```

각 도메인의 기체 ID, 지도, 현재 좌표와 방향, 시간 지연, 출발점 오차를 확인합니다. 지도와 라이다가 맞지 않거나 정지 중에 좌표가 흔들리면 주행을 보류합니다. `map → base_link`와 실제 위치를 대조하세요.

**현장 경로**는 B에서 `cp -n ../20-task-allocation/arena/graph.yaml arena21.site.yaml`로 작업용 사본을 만듭니다. RViz의 Publish Point로 경유점과 통로 양 끝을 측정하여 사본의 좌표를 대조·보정합니다. 관제와 로봇의 지도 축이 같은지, 좁은 곳에서 회전할 때 차체 전체가 벽을 벗어나는지, Nav2 계획이 일방통행을 따르는지 봅니다. 출발점 오차가 8 cm를 넘으면 어댑터가 동작 허가를 거부합니다. 이 검사만으로 주행 안전이 보장되지는 않습니다.

## 5. 한 대씩 먼저 확인하고 네 대로 비교

**A에서 관제 시작**

```bash
ros2 launch "$PWD/core.launch.py"
```

**B에서 1호기만 연결**합니다. 현장 점검을 마친 뒤에만 `--enable-motion`을 사용합니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 --graph arena21.site.yaml --enable-motion
```

**C에서 1호기 검증** · `READY nav2 waffle1`을 확인한 후 `python3 task.py patrol goal1 --robot waffle1`을 실행합니다. 모서리와 출구의 정지 위치, 경로와 스캔을 대조합니다. 다른 기체도 한 대씩 자기 번호의 목적지로 확인합니다. 문제가 있으면 다중 주행을 시작하지 않습니다.

**21강의 실제 배정 경로도 확인합니다.** 기본 조건에서는 1호기 G1·G4, 2호기 G3, 3호기 G2, 4호기 G4·G1입니다. 한 번에 한 대와 한 목표만 확인하세요. 매번 완료와 정지를 확인하고 B를 종료한 뒤 안전하게 출발점에 다시 정렬합니다. 다음 기체의 이름으로 B를 새로 열고 C에서 목적지를 지정합니다. 예를 들어 B에서 `--names waffle2`만 선택한 경우 C에서 `python3 task.py patrol goal3 --robot waffle2`를 실행합니다.

**네 대 연결** · 한 대 검사를 마치고 모든 기체를 각 출발점에 정렬합니다. B에서 이전 어댑터를 종료하고 아래를 실행합니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph arena21.site.yaml --enable-motion
```

## 6. C에서 21강 두 회차 실행

시뮬레이션과 실물 저장소가 다르면 실물용 `~/waffle-mpx-lyrical/lessons/physical-ai/work/21.py`에 본인이 작성한 함수를 반영합니다. 기존 파일은 보존하세요.

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 21
cd ../21-reassignment
source ../../tools/waffle_env.bash rmf
```

시험 4/4와 B의 `READY nav2 waffle1 waffle2 waffle3 waffle4`를 확인합니다. B의 LOG 다음 절대 경로만 입력합니다. C에서 현장 그래프로 두 계획을 먼저 확인합니다.

```bash
read -r -p "첫 LOG 경로 > " FIRST
python3 mission.py keep --run "$FIRST"
python3 mission.py student --run "$FIRST"
```

두 계획에 등장하는 **모든 경로**를 한 대씩 검증했는지 확인합니다. 필요하면 5단계로 돌아가 `python3 task.py patrol goal4 --robot waffle1`처럼 각 배정의 기체와 목적지로 단독 점검을 추가합니다. 다시 H에 정렬한 뒤 B를 재시작하고 FIRST를 갱신합니다. 좌표를 바꾸면 선택 결과도 달라질 수 있습니다. 0.185 m/s는 모의 비교용 추정치입니다. 실물 속도 상한과 정지·회전 시간이 다르므로 실제 시간은 로그로 평가합니다.

**첫 회차** · 현장 책임자가 위 조건과 통로를 확인한 뒤에만 아래 명령을 한 번 실행합니다. `--field-ready`는 조작자가 확인했다는 표시입니다.

```bash
python3 mission.py keep --run "$FIRST" --send nav2 --field-ready
```

B의 네 건 완료와 기체 정지를 확인합니다. C에서 `python3 ../19-open-rmf/report.py "$FIRST"`로 4/4를 확인하고 B를 종료합니다. 구동을 안전하게 차단하고 네 대를 원래 H에 정렬합니다. 브링업과 각 RViz 위치·방향을 다시 확인합니다. B에서 4단계의 읽기 전용 검사를 현장 그래프로 반복한 뒤 5단계의 네 대 연결 명령으로 새 회차를 엽니다.

**두 번째 회차** · READY 뒤 새 LOG를 입력합니다. C에서 계획을 읽고 통로와 정지 상태를 다시 확인합니다.

```bash
read -r -p "두 번째 LOG 경로 > " SECOND
python3 mission.py student --run "$SECOND"
```

```bash
python3 mission.py student --run "$SECOND" --send nav2 --field-ready
```

4/4 완료와 정지를 확인한 뒤 C에서 비교합니다.

```bash
python3 results.py "$FIRST" "$SECOND"
```

실물 두 회차끼리 비교합니다. Gazebo 결과는 별도로 기록합니다. 도메인과 작업 ID, 대기 위치, 실제 완료 순서를 함께 남깁니다.

**종료** · 정지 확인 후 B, A, Nav2 각 창, 각 Pi 순으로 종료합니다. 위치가 끊기거나 경로를 벗어나거나 반복 후진하면 현장 정지 장치를 우선 사용합니다. Ctrl+C를 눌러도 접수된 주행은 계속될 수 있습니다. 이전 주문이 남아 있으면 재전송하지 마세요.
