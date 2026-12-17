# 20강 · 실기체 Waffle 네 대에 같은 과제 연결하기

**실행 위치**　각 Pi는 자기 로봇을 브링업합니다. 관제 노트북 한 대에서 로봇별 Nav2 네 세트와 Open-RMF를 실행합니다. [실습 순서와 장치별 역할](PRACTICE.md)을 먼저 확인하세요.

[Gazebo 실습](README.md)에서 두 회차를 먼저 확인합니다. 이 문서는 실물 준비용입니다. 네 도메인의 설정 생성과 소프트웨어 검사를 마쳤으며, **현장 로봇 주행은 검증 전**입니다. 주행 중에는 사람이 즉시 정지시킬 수 있도록 하고, 로봇의 팔을 접고 주변을 비우세요. 같은 네트워크에서 여러 팀이 같은 도메인 번호를 쓰면 섞이므로 팀별로 격리한 네트워크에서 사용합니다.

## 1. 준비와 번호

[실물 장비 설치](../19-open-rmf/INSTALL.md#7-실물-장비)와 [기체별 번호 설정](../19-open-rmf/NAV2.md)을 마칩니다. 각 Pi와 관제 PC에서 같은 브랜치를 사용합니다. 번호 모듈을 찾지 못하면 해당 장치의 워크스페이스에서 `colcon build --symlink-install --packages-select turtlebot3_manipulation_bringup`으로 다시 빌드하고 새 터미널을 여세요.

| 기체 | 실물 도메인 | H 출발 위치 (x, y) m | 전방 | 지정 배정 목적지 (x, y) m |
|---|---:|---|---|---|
| waffle1 | 51 | H1 (0.260, 2.440) | 동쪽 +x | G1 (1.678, 1.141) |
| waffle2 | 52 | H2 (3.878, 2.590) | 서쪽 −x | G2 (1.680, 2.360) |
| waffle3 | 53 | H3 (0.260, 0.471) | 동쪽 +x | G3 (2.458, 0.701) |
| waffle4 | 54 | H4 (3.878, 0.621) | 서쪽 −x | G4 (2.460, 1.920) |

![위에서 내려다본 가제보 배치](images/arena.png)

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
cd ~/waffle_mpx/src/lessons/20-task-allocation
for n in 1 2 3 4; do bash real_nav2.bash "waffle$n" --check || break; done
```

아래 명령은 **별도 터미널 네 개에서 각자 한 줄씩** 실행합니다. 처음에는 1호기만 시작하고 위치와 단독 경로를 확인한 뒤 나머지를 추가합니다.

```bash
bash ~/waffle_mpx/src/lessons/20-task-allocation/real_nav2.bash waffle1
bash ~/waffle_mpx/src/lessons/20-task-allocation/real_nav2.bash waffle2
bash ~/waffle_mpx/src/lessons/20-task-allocation/real_nav2.bash waffle3
bash ~/waffle_mpx/src/lessons/20-task-allocation/real_nav2.bash waffle4
```

[실물 실행기](real_nav2.bash)는 실제 라이다·AMCL과 기존 충돌 감시 설정을 사용합니다. 20강 경기장의 짧은 구간을 위해 직진 명령 상한 0.12 m/s, 회전 명령 상한 0.55 rad/s, 위치 허용 오차 0.045 m를 초기 설정으로 적용합니다. 실제 정지 능력과 도착 정확도는 현장에서 측정해야 합니다.

RViz는 별도 창에서 한 대씩 확인할 수 있습니다. 기체 번호를 바꿀 때마다 이전 RViz를 닫고 해당 기체 환경을 다시 불러오세요.

```bash
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1 &&
rviz2 -d "$(ros2 pkg prefix --share nav2_bringup)/rviz/nav2_default_view.rviz"
```

Fixed Frame을 `map`으로 두고 **2D Pose Estimate**로 실물 위치를 찍은 채 로봇 전방으로 드래그합니다. **Nav2 Goal**은 이동 명령입니다. 레이저 스캔과 벽, 기체 방향을 확인하세요. 해당 도메인에서 `ros2 lifecycle get /bt_navigator`가 active이고 `ros2 action info /navigate_to_pose`의 서버가 한 개인지 확인합니다.

## 4. 관제 연결과 현장 검사

시뮬레이터는 먼저 종료합니다. 관제 PC의 새 터미널 A·B·C 모두 다음 두 줄로 관제 도메인 29를 설정합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ../../tools/waffle_env.bash rmf
```

**B에서 먼저 읽기 전용 검사**를 실행합니다. 1호기만 준비됐다면 `--names waffle1`로 줄입니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph ../20-task-allocation/arena/graph.yaml
```

각 도메인의 기체 ID, 지도, 현재 좌표와 방향, 시간 지연, 출발점 오차를 확인합니다. 지도와 라이다가 맞지 않거나 정지 중에 좌표가 흔들리면 주행을 보류합니다. `map → base_link`와 실제 위치를 대조하세요.

**현장 경로**는 B에서 `cp -n ../20-task-allocation/arena/graph.yaml arena20.site.yaml`로 작업용 사본을 만듭니다. RViz의 Publish Point로 경유점과 통로 양 끝을 측정하여 사본의 좌표를 대조·보정합니다. 관제와 로봇의 지도 축이 같은지, 좁은 곳에서 회전할 때 차체 전체가 벽을 벗어나는지, Nav2 계획이 일방통행을 따르는지 봅니다. 출발점 오차가 8 cm를 넘으면 어댑터가 동작 허가를 거부합니다. 이 검사만으로 주행 안전이 보장되지는 않습니다.

## 5. 한 대씩 먼저 확인하고 네 대로 비교

**A에서 관제 시작**

```bash
ros2 launch "$PWD/core.launch.py"
```

**B에서 1호기만 연결**합니다. 현장 점검을 마친 뒤에만 `--enable-motion`을 사용합니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 --graph arena20.site.yaml --enable-motion
```

**C에서 1호기 검증** · `READY nav2 waffle1`을 확인한 후 `python3 task.py patrol goal1 --robot waffle1`을 실행합니다. 모서리와 출구의 정지 위치, 경로와 스캔을 대조합니다. 다른 기체도 한 대씩 자기 번호의 목적지로 확인합니다. 문제가 있으면 다중 주행을 시작하지 않습니다.

**네 대 연결** · 한 대 검사를 마치고 모든 기체를 각 출발점에 정렬합니다. B에서 이전 어댑터를 종료하고 아래를 실행합니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph arena20.site.yaml --enable-motion
```

C에서 `READY nav2`와 네 이름을 확인한 뒤 `python3 task.py cross 4`로 1회차를 진행합니다. 4/4 완료와 정지를 확인하고 `python3 report.py`의 기록 경로를 남깁니다. B에서 어댑터를 종료하고 네 대의 출발 위치와 방향을 다시 확인합니다. B에서 다시 연결한 뒤 C에서 `python3 task.py workload`로 2회차를 진행합니다. `python3 ../20-task-allocation/compare.py`에 두 실물 기록 경로를 순서대로 전달합니다. 기본 자동 선택은 시뮬레이션용입니다.

**종료** · 작업 완료 후 기체가 정지했는지 직접 확인합니다. 어댑터 B, 관제 A, 각 Nav2, 각 Pi 순서로 종료합니다. 이상 동작 시 현장 정지 장치를 우선 사용하세요. 통신이 끊긴 경우 Ctrl+C나 명령 취소만으로 실제 정지를 판단하지 않습니다.
