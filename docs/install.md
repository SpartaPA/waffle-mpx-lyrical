# 설치와 첫 실행

**실기체와 Open-RMF**는 1절까지 마친 뒤 [기체별 자동 설치와 실행 순서](real_robots.md)로 이동하세요. 2절은 전체 개발 환경을 직접 빌드하는 방법입니다. 노트북 관제 전용 설치에는 2절이 필요 없습니다.

**19강 Open-RMF**는 [19강 설치 가이드](../lessons/19-open-rmf/INSTALL.md)를 따릅니다. 모의 주행과 Gazebo는 아래 워크스페이스 빌드 없이 진행할 수 있습니다.

로봇 없이 실습하려면 제어 PC에서 1–3절을 따라 하세요. 실제 로봇을 쓸 때는 Pi에서도 워크스페이스를 빌드하고 4절로 진행합니다. Isaac 학습 실습은 NVIDIA GPU PC에서 5–6절을 추가로 실행합니다.

## 1. 운영체제와 ROS 설치

| 장치 | 설치 기준 | 설치 전 확인 |
|---|---|---|
| Raspberry Pi | 해당 Pi 기종을 지원하는 Ubuntu Server 26.04 LTS arm64 + ROS 2 Lyrical | `uname -m`이 `aarch64`인지 확인합니다. SSH, USB 3, OpenCR·LDS용 시리얼 연결을 준비합니다. |
| 제어 PC | Lyrical을 설치한 Ubuntu, Bash, RViz용 디스플레이 | ROS 기본 환경과 개발 도구를 설치합니다. |
| GPU PC | 검증 환경은 Ubuntu 24.04 amd64, NVIDIA Lyrical, RTX 5060 Laptop GPU, Isaac Sim 6.1, Python 3.12 | `nvidia-smi`에서 GPU를 확인합니다. ROS Python과 Isaac Sim Python의 ABI가 일치해야 합니다. |

26.04 호스트에는 ROS 공식 Ubuntu 설치 안내의 저장소와 서명 키를 등록합니다. 24.04 GPU 호스트에는 NVIDIA Isaac ROS 5의 **x86 Ubuntu Noble** 절차로 Lyrical 기본 패키지 저장소와 release-5.0 저장소를 등록합니다. 배포판에 맞는 저장소를 설정한 뒤 아래 명령을 실행하세요. [ROS 2 Lyrical 설치](https://docs.ros.org/en/lyrical/Get-Started/Installation/Ubuntu-Install-Debs.html) · [NVIDIA Isaac ROS 5 설치](https://nvidia-isaac-ros.github.io/v/release-5.0/getting_started/index.html)

```bash
sudo apt update
sudo apt install git build-essential cmake ros-dev-tools ros-lyrical-ros-base
source /opt/ros/lyrical/setup.bash
echo "$ROS_DISTRO"
```

## 2. 클론과 빌드

아래는 새 워크스페이스 기준입니다. 저장소 루트에 ROS 패키지들이 있으므로 `src` 자체를 클론 대상으로 사용합니다. 기존 폴더에 개인 작업이나 설치 결과가 있으면 이동하거나 덮어쓰지 말고 별도의 워크스페이스에 받습니다.

```bash
mkdir -p ~/waffle_mpx
[ -d ~/waffle_mpx/src/.git ] || git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle_mpx/src
cd ~/waffle_mpx
source /opt/ros/lyrical/setup.bash
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then sudo rosdep init; fi
rosdep update
apt-cache policy ros-lyrical-cartographer ros-lyrical-cartographer-ros ros-lyrical-cartographer-ros-msgs
```

세 패키지 모두 설치 후보(`Candidate`)가 있으면 **2.1**을 진행하세요. [#13](https://github.com/SpartaPA/waffle-mpx-lyrical/issues/13)의 Raspberry Pi 4 환경(Ubuntu 26.04 resolute, arm64)에서는 Cartographer 패키지가 apt에 없었습니다. 목록에 빠진 패키지가 있거나 후보가 `(none)`이면 **2.2**로 이동하세요. 두 절차 중 하나를 마치고 **2.3**에서 확인합니다.

### 2.1 apt로 설치

```bash
cd ~/waffle_mpx
sudo apt install liblua5.2-dev
rosdep install --from-paths src --ignore-src --rosdistro lyrical -y
colcon build --symlink-install --parallel-workers 2 --cmake-args -DBUILD_TESTING=OFF
```

### 2.2 Pi에서 Cartographer 소스 빌드

**처음 설치할 때만** 아래 명령을 실행하세요. 기존 `~/carto_ws`가 정상 동작하면 바로 아래의 **Waffle 빌드**로 이동합니다. Pi 4(4 GB)는 `free -h`와 `swapon --show`로 메모리를 확인하세요. #13에서 사용한 설정은 스왑 4 GB 이상, 패키지 동시 빌드 1개, 컴파일 작업 2개입니다. 메모리 부족으로 `cc1plus`가 종료되면 아래 `-j2`와 `LEVEL=2`를 각각 `-j1`과 `LEVEL=1`로 바꾸세요.

[Cartographer](https://github.com/ros2/cartographer/tree/1489fc933b6e0b1da936ca08af462abe559dd02e)와 [cartographer_ros](https://github.com/ros2/cartographer_ros/tree/743345256b43a7fd95765d40c7332b6f31ab66bb)의 버전을 고정합니다. 첫 패치는 Abseil의 `GUARDED_BY` 등 잠금 주석을 새 이름에 연결합니다. 두 번째 패치는 노드 기동 중 gflags가 `configuration_directory` 등을 중복 등록하는 오류를 막습니다. 패치는 `~/carto_ws/src` 안의 두 소스에만 적용됩니다.

```bash
source /opt/ros/lyrical/setup.bash
sudo apt install liblua5.2-dev libabsl-dev libgflags-dev libgoogle-glog-dev protobuf-compiler
mkdir -p ~/carto_ws/src
cd ~/carto_ws/src
git clone --single-branch -b ros2 https://github.com/ros2/cartographer.git
git clone --single-branch -b ros2 https://github.com/ros2/cartographer_ros.git
git -C cartographer checkout --detach 1489fc933b6e0b1da936ca08af462abe559dd02e
git -C cartographer_ros checkout --detach 743345256b43a7fd95765d40c7332b6f31ab66bb
git -C cartographer apply ~/waffle_mpx/src/tools/cartographer/cartographer.patch
git -C cartographer_ros apply ~/waffle_mpx/src/tools/cartographer/cartographer_ros.patch
cd ~/carto_ws
rosdep install --from-paths src/cartographer src/cartographer_ros/cartographer_ros_msgs \
  src/cartographer_ros/cartographer_ros --ignore-src --rosdistro lyrical -y
MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --executor sequential \
  --packages-up-to cartographer_ros --cmake-args -DBUILD_TESTING=OFF
```

**Waffle 빌드** 시에는 먼저 Cartographer를 불러옵니다. `rosdep`에서 방금 빌드한 세 패키지를 제외합니다.

```bash
source ~/carto_ws/install/setup.bash
ros2 pkg prefix cartographer_ros
find ~/carto_ws/install/cartographer_ros/include -name node.h
cd ~/waffle_mpx
rosdep install --from-paths src --ignore-src --rosdistro lyrical -y \
  --skip-keys "cartographer cartographer_ros cartographer_ros_msgs"
MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --symlink-install \
  --executor sequential --cmake-args -DBUILD_TESTING=OFF
```

`node.h`는 `include/cartographer_ros/` 또는 `include/cartographer_ros/cartographer_ros/` 아래에 있으면 됩니다. 설치 방식을 바꾼 뒤에도 예전 경로가 보이면 위 Waffle 빌드 명령에 `--cmake-clean-cache`를 추가해 다시 실행합니다. 새 터미널에서도 소스 빌드한 Pi는 `source ~/carto_ws/install/setup.bash`를 먼저 실행하세요.

### 2.3 빌드와 노드 기동 확인

```bash
cd ~/waffle_mpx
source src/tools/lyrical_env.bash
colcon list --names-only
ros2 pkg prefix turtlebot3_manipulation_bringup
ros2 pkg prefix turtlebot3_manipulation_cartographer
```

`colcon list`에 [동봉 패키지 8개](packages.md)가 표시되는지 확인하세요. 지도 작성 노드만 시험하려면 같은 터미널에서 아래 명령을 실행하세요. 이 명령은 모터를 구동하지 않습니다.

```bash
config_dir="$(ros2 pkg prefix --share turtlebot3_manipulation_cartographer)/config"
ros2 run turtlebot3_manipulation_cartographer online_node --ros-args \
  -p configuration_directory:="$config_dir" -p configuration_basename:=turtlebot3_2d.lua
```

`turtlebot3_2d.lua`와 `map_builder.lua`를 읽고 입력을 기다리면 정상입니다. 라이다와 TF 입력이 없으면 지도가 생성되지 않습니다. `Ctrl+C`로 시험을 종료한 뒤 다음 단계로 이동하세요.

## 3. 하드웨어 없이 제어 확인

각 터미널에서 `source ~/waffle_mpx/src/tools/lyrical_env.bash`와 `export ROS_DOMAIN_ID=42`를 실행합니다.

```bash
# 터미널 1
ros2 launch turtlebot3_manipulation_bringup robot.launch.py mode:=mock

# 터미널 2
ros2 control list_controllers
ros2 topic echo /joint_states --once
ros2 launch turtlebot3_manipulation_moveit_config move_group.launch.py
```

컨트롤러가 `active`인지 확인한 뒤 RViz의 **MotionPlanning → arm → Plan & Execute**로 관절 상태 변화를 확인합니다. [텔레옵 키, 지도 작성, 지도 저장, Nav2 실행 순서](../README.md#주행과-조작)

## 4. 실물 전환

아래 예시는 팔과 D435 장착형 한 대의 센서 확인용입니다. 다중 기체와 기본형은 [Pi·노트북별 실행 가이드](real_robots.md)를 사용하세요.

1. [D435 조립 도면](../design/README.md)과 OpenCR manipulation 펌웨어를 확인합니다. 초기 자세로 움직일 수 있으므로 팔 주변을 비웁니다.
2. Pi에서 `sudo usermod -aG dialout "$USER"` 후 다시 로그인합니다. `ls -l /dev/serial/by-id/ /dev/serial/by-path/`로 OpenCR와 LDS 포트를 구별하고 D435는 USB 3에 연결합니다.
3. Pi에서 아래 launch를 실행합니다. 아래 명령의 장치 경로를 Pi에서 확인한 값으로 바꿔 주세요. 같은 LAN의 제어 PC는 Pi와 같은 ROS 도메인을 사용합니다.

```bash
ros2 launch turtlebot3_manipulation_bringup robot.launch.py mode:=hardware \
  opencr_port:=/dev/ttyACM0 lidar_port:=/dev/ttyUSB0
# 제어 PC
ros2 topic hz /scan
ros2 topic hz /camera/color/image_raw
ros2 control list_controllers
```

## 5. Isaac Sim과 Isaac Lab 설치

검증한 GPU 호스트에서는 Sim과 Lab을 각각 별도 Python 환경에 설치했습니다. Sim은 Python 3.12 가상환경을 만들어 공식 6.1 패키지를 설치합니다. 처음 시작할 때 NVIDIA 라이선스 확인과 확장 패키지 다운로드가 필요할 수 있습니다. [Isaac Sim Python 설치](https://docs.isaacsim.omniverse.nvidia.com/6.1.0/installation/install_python.html)

```bash
python3.12 -m venv ~/isaacsim6_venv
~/isaacsim6_venv/bin/python -m pip install --upgrade pip
~/isaacsim6_venv/bin/python -m pip install 'isaacsim[all,extscache]==6.1.0.0' --extra-index-url https://pypi.nvidia.com
```

Isaac Lab은 [3.0 설치 문서](https://isaac-sim.github.io/IsaacLab/v3.0.0-EA/source/setup/installation/index.html)의 Newton 환경을 설치합니다. 예제는 기본적으로 `~/IsaacLab/.venv/bin/python`을 사용합니다. 다른 경로라면 `ISAAC_LAB_PYTHON`에 해당 Python의 절대 경로를 지정합니다. Isaac Sim과 ROS를 함께 실행하기 전에 아래 import를 확인합니다.

```bash
cd ~/waffle_mpx
source src/tools/lyrical_env.bash
export ROS_DOMAIN_ID=43
export PYTHONPATH="$PYTHONPATH:/usr/lib/python3/dist-packages"
~/isaacsim6_venv/bin/python -c 'import rclpy; from sensor_msgs.msg import Image'
mkdir -p simulation
python3 src/tools/export_urdf.py simulation/waffle.urdf
~/isaacsim6_venv/bin/python src/sim/scene.py simulation/waffle.urdf --output simulation --headless --steps 5
```

성공하면 `simulation/scene.usda`와 `simulation/waffle.usda`가 생깁니다. 텔레옵·SLAM 실습에서는 `--steps 5`를 빼고 시뮬레이터를 계속 실행합니다. 두 번째 터미널에서 같은 도메인으로 `robot.launch.py mode:=isaac`를 실행합니다. [시뮬레이터 제어 순서](../README.md#isaac-sim-61과-isaac-lab) · [Isaac ROS GPU 패키지와 실행 예](../isaac_ros/README.md)

## 6. 배포 체크포인트로 색상 집기 평가

체크포인트 두 개는 학습된 행동 헤드와 궤적 예측층입니다. 처음 한 번 인터넷에 연결해 지정된 Hugging Face 시각·언어 백본을 받아야 합니다. 아래는 GPU 호스트에서 5절을 완료한 상태를 전제로 합니다. 기본 ROS와 Sim 설정이 끝났다면 이 평가에는 실물 로봇이 필요하지 않습니다.

```bash
cd ~/waffle_mpx/src
LAB="${ISAAC_LAB_PYTHON:-$HOME/IsaacLab/.venv/bin/python}"
"$LAB" -m pip install -r learning/requirements.txt matplotlib
(cd learning/checkpoints && sha256sum -c SHA256SUMS)
RUN="$HOME/waffle_mpx/learning_runs"
mkdir -p "$RUN"
OUT="$RUN/public-eval-$(date +%Y%m%d-%H%M%S)"
export ISAAC_LAB_PYTHON="$LAB"
~/isaacsim6_venv/bin/python sim/evaluate_pick_place.py ../simulation/scene.usda \
  learning/checkpoints/waffle-color-73.npz "$OUT" --controller color \
  --parent-vla learning/checkpoints/waffle-hf-vla.pt --layouts 4 --seed 8601 --decisions 92
python3 learning/audit_color_eval.py learning/checkpoints/waffle-color-73.npz "$OUT"
"$LAB" learning/plot_pick_place.py "$OUT" "$OUT/paired-trial.png" --layout 0
```

[데이터 다운로드와 HF 정책 학습](../learning/README.md) · [색상별 시연 생성과 재학습](../learning/color-pick-place.md) · [배포 모델의 8회 평가 기록](../learning/color-heldout-8601.json)
