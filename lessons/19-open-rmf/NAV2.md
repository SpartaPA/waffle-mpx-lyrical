# 19강 실물 실습 · Waffle MPX와 Nav2

[모의 실습](README.md)을 먼저 실행해 `task.py`의 명령과 로그를 익힙니다. 실물에서는 **로봇 한 대씩** 자기 지도와 초기 위치, 실제 경로, 정지 동작을 확인한 뒤 참여 대수를 늘립니다. 이 저장소에 포함한 실행 기록은 모의 주행에서 얻었습니다. 실물 주행 검증은 남아 있습니다.

## 1. 로봇마다 ROS 도메인을 분리하기

[설치와 빌드](INSTALL.md#7-실물-장비)를 마치고 새 Bash 터미널에서 시작합니다. Pi마다 번호 스티커를 붙이고 한 네트워크에서 한 번호를 한 번만 씁니다. 실습용 이름은 사용자가 정합니다. 하드웨어 시리얼 번호와 자동으로 연결되지는 않습니다.

모든 Waffle이 `/tf`, `/odom`, `/scan`, `/navigate_to_pose`를 사용합니다. 각 Pi와 해당 Nav2만 같은 도메인을 공유합니다. 관제 PC의 `fleet.py`가 로봇마다 독립적인 `rclpy.Context`와 TF 버퍼를 만들어 연결합니다.

| 대상 | 기본 ROS_DOMAIN_ID | 어디서 실행하나 |
|---|---:|---|
| Open-RMF 코어, 어댑터, 작업 요청 | 29 | 관제 PC |
| waffle1 / home1 | 51 | Pi 1과 PC의 Nav2 1, RViz 1 |
| waffle2 / home2 | 52 | Pi 2와 PC의 Nav2 2, RViz 2 |
| waffle3 / home3 | 53 | Pi 3과 PC의 Nav2 3, RViz 3 |
| waffle4 / home4 | 54 | Pi 4와 PC의 Nav2 4, RViz 4 |

- [관제 PC와 Pi의 설치·빌드·확인](INSTALL.md#7-실물-장비)과 [실물 기동과 펌웨어 준비](../../README.md#실물-기동과-펌웨어)를 완료합니다. Open-RMF는 관제 PC에 설치합니다.
- 같은 네트워크에서 다른 조와 도메인이 겹치면 먼저 네트워크를 분리합니다. 모의 실습에 쓴 `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`는 **실물용 터미널에서 해제**합니다. 동일한 DDS 설정을 쓰고 모든 PC와 Pi의 시계를 동기화합니다. 인터넷으로 로봇을 제어하는 구성은 이 실습에서 다루지 않습니다.
- 팔을 접고 작업 공간을 비웁니다. 실제 로봇을 볼 수 있고 즉시 정지시킬 수 있는 담당자를 둡니다. 시동 시 팔이 움직일 수 있습니다. 자신의 장비에서 사용할 정지 수단을 먼저 확인합니다.
- [저장소의 지도 작성·저장 절차](../../README.md#주행과-조작)를 따라 한 번 만든 지도 YAML과 이미지 파일을 모든 Nav2 인스턴스에 사용합니다. 원점, 축 방향, 해상도가 모두 같아야 합니다. 매핑용 Cartographer를 종료합니다.

## 2. 각 Pi와 Nav2 시작

[waffle_env.bash](../../tools/waffle_env.bash)는 ROS와 워크스페이스를 읽고 현재 터미널의 `WAFFLE_NAME`, `ROS_DOMAIN_ID`, Fast DDS 설정을 맞춥니다. 모의 실습 전용 통신 범위도 해제합니다. `rmf`를 선택하면 기체 이름을 해제하고 관제 도메인 29와 RMF 환경을 불러옵니다. 스크립트 자체는 모터를 구동하지 않습니다.

**Pi에 번호 저장하기 (선택)** · Pi 1의 `~/.bashrc`에 아래 한 줄을 넣습니다. 이미 같은 변수가 있으면 그 줄을 고칩니다. Pi 2~4는 각각 `waffle2`, `waffle3`, `waffle4`로 바꿉니다. 여러 대를 띄우는 관제 PC에는 한 기체 이름을 고정하지 않습니다.

```bash
export WAFFLE_NAME=waffle1
```

새 터미널에서 `source ~/waffle_mpx/src/tools/waffle_env.bash`만 실행하면 저장한 이름을 읽습니다. 이름을 직접 지정하면 그 터미널에 지정한 값이 적용됩니다. 환경을 바꾸기 전에는 기존 로봇 프로세스를 정상 종료합니다. 다른 셸에서 환경을 바꿔도 이미 실행 중인 노드는 바뀌지 않습니다.

아래는 waffle1 예시입니다. 다른 로봇은 **세 터미널 모두** 같은 이름으로 바꿉니다. 로봇별로 Nav2 한 세트만 띄웁니다. `ls -l /dev/serial/by-id /dev/serial/by-path`로 장치 포트를 대조하세요. 각 단계에서 환경 설정이 실패하면 다음 명령을 실행하지 않습니다.

**Pi 1**

```bash
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1 &&
ros2 launch turtlebot3_manipulation_bringup robot.launch.py mode:=hardware robot_name:="$WAFFLE_NAME" \
  opencr_port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
```

`robot_name`을 생략하면 `WAFFLE_NAME`을 읽습니다. 두 값이 다르거나 현재 도메인이 선택한 기체와 다르면 기동을 거부합니다. 기존의 이름 없는 단독 기동도 지원합니다. 번호를 쓰는 실습에서는 반드시 위 설정을 적용합니다. 기체가 올라간 후 해당 도메인에서 `ros2 node list`에 `/waffle1_state_publisher`가 하나 보이는지 확인합니다.

**관제 PC의 Nav2 1 터미널**

```bash
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1 &&
ros2 launch turtlebot3_manipulation_bringup navigation.launch.py \
  map:="$HOME/waffle_map.yaml" use_composition:=False
```

이 실습은 `use_composition:=False`로 Nav2 노드를 별도 프로세스에 띄웁니다. ROS 2 Lyrical에서 네 세트를 시험할 때 기본 구성은 종료 중 컨테이너가 멈추는 경우가 있었습니다. 별도 프로세스 구성은 CPU와 메모리 사용량이 달라지므로 한 대부터 확인합니다.

### PC 한 대에서 4대의 초기 위치 지정하기

각 Pi에서는 브링업을 실행합니다. **관제 PC에서 Nav2는 기체마다 하나씩 계속 실행하고, RViz는 한 번에 한 창만 열어도 됩니다.** 위 Nav2 명령을 터미널 4개에서 각각 `waffle1`, `waffle2`, `waffle3`, `waffle4`로 실행합니다. 처음에는 한 대씩 위치 확인까지 마친 뒤 다음 대를 추가하는 편이 좋습니다.

각 RViz 프로세스는 실행할 때 지정한 도메인의 AMCL에만 `/initialpose`를 보냅니다. RMF 도메인 29에서는 51~54의 AMCL에 초기 위치를 보낼 수 없습니다. `fleet.py`는 각 기체의 위치를 읽으며 RViz의 초기 위치를 중계하지 않습니다.

**관제 PC의 별도 RViz 터미널**에서 1호기부터 확인합니다. 출력에 `waffle1`, `ROS_DOMAIN_ID=51`, `/waffle1_state_publisher` 하나가 표시되고 `/amcl`이 `active`인지 봅니다.

```bash
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1 &&
ros2 node list --spin-time 3 | grep state_publisher &&
ros2 lifecycle get /amcl --spin-time 3
```

처음 조회할 때는 ROS 노드를 발견하는 데 시간이 걸립니다. 목록이 비어 있거나 `Node not found`가 나오면 잠시 뒤 다시 조회하세요. 계속 보이지 않으면 먼저 Pi와 PC의 기체 이름, 도메인 번호, 네트워크를 대조합니다.

이름과 상태가 맞으면 같은 터미널에서 실행합니다.

```bash
rviz2 -d "$(ros2 pkg prefix --share nav2_bringup)/rviz/nav2_default_view.rviz"
```

1. 기체를 정지 상태로 두고 RViz의 Fixed Frame을 `map`으로 설정합니다. 지도와 기체 번호를 다시 확인합니다.
2. **2D Pose Estimate**를 누릅니다. 지도에서 실제 기체의 중심을 누른 채 기체 전방으로 드래그한 뒤 놓습니다. **Nav2 Goal**은 주행 명령이므로 이 단계에서는 누르지 않습니다.
3. 라이다 스캔과 지도 벽이 겹치고 로봇 화살표가 실제 방향과 맞으면 **RViz 창만** 닫습니다. 위치가 틀리면 2번부터 다시 지정합니다.
4. 같은 터미널에서 아래를 실행합니다. `map → base_link` 변환이 생긴 뒤 `/bt_navigator`가 `active`, 액션 서버가 1개인지 확인합니다. 초기 위치 지정 전에는 Nav2가 이 변환을 기다릴 수 있습니다.

```bash
ros2 lifecycle get /bt_navigator
ros2 action info /navigate_to_pose
ros2 topic echo /amcl_pose geometry_msgs/msg/PoseWithCovarianceStamped \
  --once --qos-reliability reliable --qos-durability transient_local --timeout 5
```

같은 RViz 터미널에서 첫 명령의 이름을 `waffle2`(52), `waffle3`(53), `waffle4`(54)로 바꾸며 위 과정을 반복합니다. 매번 **RViz를 새로 실행**합니다. 이미 열린 창은 다른 터미널의 환경변수 변경을 따라가지 않습니다. 4개 창을 동시에 쓰려면 각자 별도 터미널에서 해당 기체 환경을 불러온 후 실행합니다.

RViz를 닫아도 각 Nav2의 AMCL이 계속 위치를 추정합니다. 이름을 지정한 실물용 실행에서는 AMCL의 위치 저장 파일도 기체별로 분리합니다. 기본 경로는 `~/.ros/waffle1_amcl_pose.yaml` 등이며 `ROS_HOME`을 설정했다면 그 디렉터리를 씁니다. 저장된 위치를 자동으로 불러오지 않으므로 Nav2를 다시 시작하면 초기 위치를 다시 지정합니다.

**검증 범위** · 한 PC에서 모의 라이다와 오도메트리를 사용해 Nav2와 AMCL 네 세트를 실행했습니다. RViz와 같은 형식의 `/initialpose`를 51~54에 한 번씩 보냈을 때 각 도메인이 자기 메시지 한 건만 받았고 29에서는 수신하지 않았습니다. 위치 전송을 끝낸 뒤에도 `fleet.py`의 읽기 전용 검사에서 네 기체의 위치를 확인했습니다. 실물 Pi 간 통신, RViz 마우스 조작과 주행은 현장에서 확인해야 합니다.

초기 위치 확인과 실제 주행 검증은 별개입니다. `Failed to transform initial pose in time`이 반복되면 Pi와 PC의 시간 동기화, `odom → base_footprint` 변환 시각을 확인합니다. `Inconsistent configuration in collision checking`이 뜨면 주행 전에 실제 차체 크기와 Nav2의 costmap `footprint`, 경로 추종기의 `consider_footprint` 설정을 대조합니다.

관제 연결 전에는 한 대씩 짧은 경로에서 Nav2 Goal과 취소를 확인하고 제자리로 돌아옵니다. 이후 RViz Goal, 텔레옵, 다른 작업 클라이언트를 동시에 사용하지 않습니다.

## 3. 현장의 좌표로 경로 만들기

Nav2의 점유 지도 `waffle_map.yaml`과 RMF의 경로 그래프 `lab.site.yaml`은 역할이 다릅니다. 전자는 벽과 주행 가능 공간을 표시하고 후자는 로봇이 방문할 지점과 공유 통로를 정의합니다. 어댑터는 RMF `L1`의 (x, y, yaw)를 Nav2 `map`에서 그대로 사용합니다. 단위는 m와 rad입니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
cp -n config/graph.yaml lab.site.yaml
```

1. RViz의 Fixed Frame을 `map`으로 둡니다. 같은 로봇 도메인의 터미널에서 `ros2 topic echo /clicked_point`를 켜고 RViz **Publish Point**로 바닥의 지점을 찍어 `point.x`와 `point.y`를 읽습니다. 이미지의 픽셀 좌표를 입력하면 안 됩니다.
2. `lab.site.yaml`의 `vertices` 열 곳에서 맨 앞 두 숫자만 바꿉니다. 예를 들어 `[-3.0, 2.0, {name: home1, ...}]`의 첫 두 값이 1번 로봇의 출발 좌표입니다. `home1~4`는 서로 다른 대기 위치, `goal1~4`는 통로를 벗어난 도착 위치입니다. `west`와 `east`는 좁은 구간 양 끝의 **여유 공간**에 놓습니다. 정점 순서, 속성, 양방향 차선과 `mutex: C`를 유지합니다.
3. 1·3번은 서쪽에서 동쪽, 2·4번은 동쪽에서 서쪽으로 건너는 구조입니다. 실습에 쓰는 모든 구간을 RViz에서 확인하세요. [그래프 그림](README.md#통로-c에서-무엇을-보나)과 다른 구조의 공간에는 이 실습 경로를 적용하지 않습니다.
4. 각 구간에서 Nav2가 계획한 경로가 지정한 쪽으로만 이어지는지 확인합니다. RMF는 구간 목표를 보냅니다. Nav2가 장애물을 피해 다른 길을 택할 수 있고, 목표 허용 오차만큼 일찍 성공할 수도 있습니다. 로봇이 통로를 완전히 빠져나오기 전에 다음 로봇이 들어오지 않도록 대기점과 출구에 충분한 여유를 둡니다. 경로가 겹치거나 우회로가 통로를 가로지르면 여러 대를 투입하지 않습니다.
5. [fleet.yaml](config/fleet.yaml)의 RMF 계획 반경과 속도는 수업 예시입니다. 실제 장비의 점유 영역·속도와 [Nav2 설정](../../turtlebot3_manipulation_bringup/config/nav2.yaml)을 대조합니다. 이 값은 실제 구동 속도를 제한하지 않습니다. 배터리 상태는 실측하지 않으므로 각 장비에서 확인합니다.

## 4. 주행 없이 확인한 뒤 한 대부터 실행

현장 설정이 끝나면 [실물 튜닝 순서](PRACTICE.md#8-2-실물-튜닝-순서)에서 차체 크기, 속도와 도착 기준을 확인합니다.

관제 PC에서 **RMF용 터미널 A, B, C마다** 아래를 실행합니다. 로봇의 51~54와 구분합니다. 모의 실습 프로세스는 먼저 종료합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ../../tools/waffle_env.bash rmf
```

**번호만 먼저 확인하기** · 현장 그래프 작성 전에도 Nav2와 위치 추정이 준비되어 있다면 `python3 fleet.py --mode nav2 --names waffle3`로 3호기만 확인할 수 있습니다. 이때 출력하는 `home_error`는 예제 지도 기준입니다. 현장 지도 적용 후 다시 확인합니다.

`--names`는 기체별 도메인에서 `/robot_description` 발행 노드 이름과 수를 검사합니다. 누락·중복·불일치가 있으면 등록을 거부합니다. 등록 후에도 이 조건을 확인합니다. 같은 기체에 붙인 번호가 실제 스티커와 일치하는지 확인하고 각 Pi를 한 대씩 켜서 검증하세요.

**B에서 먼저 연결 확인** · 코어가 없어도 동작합니다. 아래 명령은 Nav2 목표를 보내지 않고 종료합니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml
```

`domain`, `map=(x,y,yaw)`, `age`, `home_error`를 RViz와 대조합니다. 읽기 전용에서는 출발점 오차가 커도 값을 보여 줍니다. 목표 전송을 허용할 때는 각 출발점에서 0.35m 이내여야 합니다. 이 검사는 좌표 보정이나 장애물 검사를 대신할 수 없습니다.

**A에서 코어 실행**

```bash
ros2 launch "$PWD/core.launch.py"
```

**B에서 주행 허용** · 원본 예제 그래프와 내용이 같은 복사본은 거부합니다. `READY nav2 waffle1`이 나오면 이 도메인의 RMF 요청이 실제 이동을 시작할 수 있습니다.

```bash
python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml --enable-motion
```

**C에서 1번 로봇에 지시**

```bash
python3 task.py cross 1
```

작업이 끝나고 로봇이 실제로 도착했는지 확인합니다. 복귀 경로도 확인한 뒤 `python3 task.py patrol home1 --robot waffle1`으로 복귀시킬 수 있습니다. 새 회차에서는 모든 로봇이 정지한 뒤 B를 종료하고, 출발점에 다시 배치합니다.

**2~4대로 확대** · 아래는 4대 예시입니다. 1호기와 2호기만 쓰면 `--names waffle1 waffle2`로 줄입니다. 두 명령에 같은 이름 목록을 사용하세요.

```bash
# B에서 먼저 확인
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph lab.site.yaml
# B에서 모든 로봇의 위치와 경로를 확인한 뒤
python3 fleet.py --mode nav2 --names waffle1 waffle2 waffle3 waffle4 --graph lab.site.yaml --enable-motion
# C에서 READY에 4대가 모두 표시된 뒤
python3 task.py cross 4
```

**3호기와 4호기만 사용할 경우** · `--names waffle3 waffle4`는 53번과 54번 도메인, home3과 home4를 사용합니다. `cross 2`와 `home 2`는 항상 1, 2호기를 지시합니다. 일부 기체만 선택했다면 실제 이름을 지정해 `python3 task.py patrol goal3 --robot waffle3`처럼 한 대씩 요청합니다. 기존 수동 도메인 방식인 `--robots N --domains ...`는 기체 이름 검사 기능이 없고 `--names`와 함께 쓸 수 없습니다.

## 5. 취소·종료·복구

- 정상 취소는 관제 도메인 C에서 `python3 task.py cancel 작업ID`를 사용합니다. 전체 ID는 B의 `TASK` 줄과 `tasks.csv`에 있습니다. 요청 응답 뒤에도 Nav2 목표 종료와 차체 정지를 직접 확인합니다.
- 평상시에는 작업을 마치거나 취소한 후 **B → A → 각 Nav2 → 각 Pi** 순으로 종료합니다. B에서 Ctrl+C를 누르면 자신이 보낸 미완료 목표에 취소를 요청하고 최대 5초간 결과를 기다립니다. 새 목표는 이전 목표 종료를 확인한 뒤 보냅니다.
- TF가 2초보다 오래됐거나 0.5초보다 더 미래인 경우, 액션 서버가 사라지거나 중복된 경우, Nav2 거절·실패, 목표 120초 초과, 통로 관리자의 상태 누락 등은 어댑터를 중단하고 전체 취소를 시도합니다. 오류 후 자동 재출발하지 않습니다.
- **통신 두절 시 취소 요청이 도착하지 않을 수 있습니다.** 로봇이 보이지 않거나 정지가 불확실하면 현장에서 즉시 안전하게 정지시키고 다른 로봇의 접근을 막습니다. RMF의 통로 해제 표시만 보고 재진입시키지 않습니다. 모든 차체와 기존 목표, 통로, 위치 추정을 확인한 뒤 처음부터 다시 연결합니다.
- 연결이 안 되면 각 로봇 도메인에서 `ros2 run tf2_ros tf2_echo map base_link`, `ros2 action info /navigate_to_pose`, `ros2 lifecycle get /bt_navigator`를 확인합니다. 잘못된 도메인, 중복 Nav2, 시계 오차, AMCL 초기 위치, DDS 네트워크 순으로 확인합니다. 주행 허용 옵션은 이 문제들을 해결해 주지 않습니다.

구현은 [Nav2의 NavigateToPose](https://github.com/ros-navigation/navigation2/blob/lyrical/nav2_msgs/action/NavigateToPose.action)를 이용합니다. `map → base_link`로 위치를 읽고 `STATUS_SUCCEEDED`와 결과 코드 0이 모두 확인된 목표만 완료 처리합니다. 어댑터에서 `/cmd_vel`을 직접 발행하지 않습니다.
