# 19강 설치 가이드 · Waffle 1~4대와 Open-RMF

**수업 기본 구성은 Ubuntu 데스크톱 한 대에서 Gazebo와 한국어 관제 화면을 함께 실행하는 방식입니다.** 첫 설치는 아래 1~5절을 순서대로 진행합니다. 이미 설치한 항목은 건너뜁니다. 로봇 대수를 바꿀 때는 다시 설치할 필요가 없습니다.

| 하고 싶은 실습 | 설치할 항목 | 실습 폴더에서 설치 확인 |
|---|---|---|
| **Gazebo + 한국어 화면 + 공식 웹** | [1. 저장소](#1-저장소-받기) → [2. ROS](#2-ros-2-lyrical) → [3. RMF](#3-open-rmf) → [4. Gazebo](#4-gazebo-jetty) → [5. 웹](#5-docker와-웹) | `bash check_setup.bash full` |
| 기본 모의 주행 | 1~3절 | `bash check_setup.bash mock` |
| 모의 주행 + 웹 | 1~3절, 5절 | `bash check_setup.bash web` |
| Gazebo만 띄우고 터미널로 지시 | 1~4절 | `bash check_setup.bash gazebo` |
| 저장된 실행 기록 재생 | 1절, [6. 기록 재생](#6-기록-재생) | `bash check_setup.bash replay` |
| 실물 Waffle과 Nav2 | [7. 실물 장비](#7-실물-장비)에서 PC와 Pi 분리 | PC는 `nav2`, Pi는 `pi` |

설치 확인 명령은 현재 환경을 읽고 누락된 항목을 출력합니다. 패키지 설치, 컨테이너 실행, 로봇 연결과 주행은 하지 않습니다. 명령은 **Bash**에서 실행합니다.

## 1. 저장소 받기

**처음 받는 경우** 아래 명령을 한 번만 실행합니다. Gazebo가 로봇 메시를 읽으므로 저장소 전체를 받습니다. 실습 폴더만 복사하면 차체 모델이 누락됩니다.

```bash
sudo apt update
sudo apt install git
mkdir -p ~/waffle_mpx
git clone --single-branch --branch feature/lesson19-open-rmf \
  https://github.com/SpartaPA/waffle-mpx-lyrical.git ~/waffle_mpx/src
cd ~/waffle_mpx/src/lessons/19-open-rmf
```

**기존 저장소가 있는 경우** `git status`에서 작업 중인 변경 사항을 확인하고 보존한 다음 전환합니다. 아래 경로는 기본 클론 위치입니다. 별도 작업 폴더를 쓰면 해당 경로에서 진행합니다.

```bash
cd ~/waffle_mpx/src
git status --short --branch
git fetch origin +refs/heads/feature/lesson19-open-rmf:refs/remotes/origin/feature/lesson19-open-rmf
git switch feature/lesson19-open-rmf && git pull --ff-only origin feature/lesson19-open-rmf
cd lessons/19-open-rmf
```

`git pull --ff-only`로 갱신되지 않으면 기존 폴더를 보존하고 빈 폴더에 새로 받으세요. 이전에 작성한 실습 파일만 복사하세요.

`already checked out at`이 나오면 메시지에 표시된 작업 폴더의 `lessons/19-open-rmf`로 이동합니다. 이후 **실습 폴더**는 `demo.py`, `config/`, `web/`가 보이는 이 위치입니다. [기록 재생만 할 경우 6절](#6-기록-재생)로 이동합니다.

## 2. ROS 2 Lyrical

먼저 OS와 아키텍처를 확인합니다. 실습용 PC에서는 그래픽 세션이 필요합니다. Python 패키지 충돌을 피하려면 다른 ROS 배포판, Conda, venv가 활성화되지 않은 터미널을 사용합니다.

```bash
. /etc/os-release
echo "$PRETTY_NAME / $VERSION_CODENAME"
dpkg --print-architecture
locale charmap
ls /opt/ros/lyrical/setup.bash
```

| 확인 결과 | 다음 단계 |
|---|---|
| `/opt/ros/lyrical/setup.bash`가 이미 있음 | 이 절 마지막의 **ROS 확인**으로 이동 |
| Ubuntu 26.04 · `resolute` | 공통 저장소 설정 후 **ROS 설치** |
| Ubuntu 24.04 · `noble` · amd64 | 공통 저장소 설정과 **24.04 전용 단계**를 모두 진행 |
| `jazzy`, `humble` 등 다른 배포판만 있음 | 해당 환경을 해제하고 OS에 맞는 Lyrical 경로로 설치 |

새 PC의 기본 경로는 [ROS 2 Lyrical 공식 Ubuntu 설치 안내](https://docs.ros.org/en/lyrical/Get-Started/Installation/Ubuntu-Install-Debs.html)의 Ubuntu 26.04입니다. 수업에서 4대 주행을 확인한 PC는 Ubuntu 24.04 amd64에 NVIDIA의 Lyrical 패키지를 설치한 환경입니다. Ubuntu 24.04에 26.04용 저장소를 등록하지 마세요.

### 공통 저장소 설정

`locale charmap`이 `UTF-8`이면 기존 한국어 설정을 유지합니다. 다른 값이면 위 공식 안내의 UTF-8 환경 설정을 먼저 진행합니다. ROS 저장소가 등록된 PC에서는 이 단계를 생략합니다. 아래 명령은 [ros2-apt-source 1.3.0](https://github.com/ros-infrastructure/ros-apt-source/releases/tag/1.3.0)의 OS별 패키지로 서명 키와 apt 설정을 등록합니다.

```bash
sudo apt update
sudo apt install ca-certificates curl gnupg software-properties-common
sudo add-apt-repository -y universe
. /etc/os-release
version=1.3.0
deb="ros2-apt-source_${version}.${VERSION_CODENAME}_all.deb"
tmpdir=$(mktemp -d)
curl -fL "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${version}/${deb}" \
  -o "$tmpdir/$deb" && sudo dpkg -i "$tmpdir/$deb"
```

### 24.04 전용 단계

**Ubuntu 24.04 amd64에서만** 실행합니다. 공식 ROS 저장소에서 개발 도구를 받고, Lyrical 바이너리는 [NVIDIA Isaac ROS Buildfarm](https://nvidia-isaac-ros.github.io/v/release-5.0/getting_started/isaac_ros_buildfarm_cdn.html)에서 받습니다. 아래는 [Isaac ROS 5.0의 x86 Noble 설정](https://nvidia-isaac-ros.github.io/v/release-5.0/getting_started/index.html)입니다. 19강에서 Isaac Sim을 설치할 필요는 없습니다.

```bash
. /etc/os-release
if [[ "$VERSION_CODENAME" == noble && "$(dpkg --print-architecture)" == amd64 ]]; then
  base=https://isaac.download.nvidia.com/isaac-ros
  key=/usr/share/keyrings/nvidia-isaac-ros.gpg
  tmpdir=$(mktemp -d)
  if curl -fsSL "$base/repos.key" -o "$tmpdir/isaac.key" &&
     gpg --dearmor -o "$tmpdir/isaac.gpg" "$tmpdir/isaac.key" &&
     sudo install -m 0644 "$tmpdir/isaac.gpg" "$key"; then
    echo "deb [signed-by=$key] $base/release-5.0 noble main" |
      sudo tee /etc/apt/sources.list.d/nvidia-isaac-ros.list
    echo "deb [arch=amd64 signed-by=$key] $base/ubuntu/main noble main" |
      sudo tee /etc/apt/sources.list.d/nvidia-isaac-ros-buildfarm.list
  fi
fi
```

### ROS 설치

`apt-cache policy`에서 각 패키지에 설치 후보 버전이 보이는지 확인합니다. `Candidate: (none)`이거나 결과가 비어 있으면 위에서 선택한 OS와 저장소부터 확인합니다.

```bash
sudo apt update
apt-cache policy ros-lyrical-ros-base ros-lyrical-rmf-fleet-adapter-python
sudo apt install ros-lyrical-ros-base ros-lyrical-rmw-fastrtps-cpp
```

**ROS 확인** · 첫 줄을 실행한 터미널에서 `lyrical`과 `ros2` 경로가 출력돼야 합니다.

```bash
source /opt/ros/lyrical/setup.bash
echo "$ROS_DISTRO"
command -v ros2
```

## 3. Open-RMF

**관제 PC 한 대에 설치합니다.** 모의 실습과 Gazebo 실습은 이 저장소의 ROS 패키지 빌드가 필요 없습니다. 실습용 PC에 이미 패키지가 준비돼 있다면 아래 설치 확인부터 진행합니다.

```bash
sudo apt update
sudo apt install ros-lyrical-ros2launch ros-lyrical-rmf-traffic-ros2 \
  ros-lyrical-rmf-task-ros2 ros-lyrical-rmf-fleet-adapter \
  ros-lyrical-rmf-fleet-adapter-python ros-lyrical-rmf-fleet-msgs \
  ros-lyrical-rmf-task-msgs ros-lyrical-rmf-traffic-msgs \
  ros-lyrical-rmf-building-map-msgs python3-numpy python3-yaml \
  python3-pil python3-tk fonts-dejavu-core fonts-noto-cjk
```

**설치 확인** · 실습 폴더에서 실행합니다. 새 터미널마다 `source ./env.bash`를 실행합니다. [환경 파일](env.bash)은 시스템 Lyrical을 우선 사용합니다. RMF가 시스템에 없을 때만 이 PC의 `~/.cache/waffle-mpx/lesson19/opt/ros/lyrical`에 미리 준비한 패키지를 읽습니다. 새 PC에서는 위 apt 설치로 충분합니다.

```bash
source ./env.bash
bash check_setup.bash mock
```

여기서 기본 모의 주행만 하려면 `python3 demo.py --robots 2`로 시작하고 [터미널 B에서 작업을 보냅니다](README.md#2-첫-실습은-터미널-두-개로-시작하기). 웹으로 조작하려면 5절까지 설치한 뒤 실행합니다.

## 4. Gazebo Jetty

[ROS 2 Lyrical에 맞는 Gazebo Jetty](https://gazebosim.org/docs/jetty/ros_installation/)를 ROS 패키지로 설치합니다. GUI에서 사용할 Waffle과 팔 모델은 저장소에 들어 있습니다.

```bash
sudo apt install ros-lyrical-ros-gz-sim ros-lyrical-gz-tools-vendor \
  ros-lyrical-gz-transport-vendor ros-lyrical-gz-msgs-vendor python3-protobuf
source ./env.bash
gz sim --versions
bash check_setup.bash gazebo
```

`gz sim --versions`에서 `10.x`가 표시되는지 확인합니다. 웹이 필요 없으면 `python3 demo.py --robots 4 --gazebo`를 사용합니다. **한국어 버튼으로 조작하려면 아래 5절로 진행합니다.**

## 5. Docker와 웹

웹은 **amd64 관제 PC**에서 실행합니다. [고정한 공식 이미지 두 개](web/compose.yaml)의 Linux 실행 대상은 amd64입니다. 로봇별 Pi에는 웹을 설치하지 않습니다. 일반 사용자 터미널에서 다음 두 명령이 성공하면 **수업 전 이미지 준비**로 바로 이동합니다.

```bash
docker compose version
docker info
```

### Docker가 없는 새 PC

아래는 [Docker 공식 Ubuntu 설치 안내](https://docs.docker.com/engine/install/ubuntu/)의 apt 저장소를 이용하는 방법입니다. 이미 Ubuntu의 `docker.io`를 사용하면 기존 엔진을 유지하고 `apt-cache policy docker-compose-v2`에서 설치 후보를 확인한 뒤 `sudo apt install docker-compose-v2`로 Compose만 추가할 수 있습니다. 기존 엔진과 Docker CE 설치 명령을 함께 적용하지 마세요.

```bash
sudo apt update
sudo apt install ca-certificates curl
sudo install -d -m 0755 /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod 0644 /etc/apt/keyrings/docker.asc
. /etc/os-release
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" |
  sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl start docker
docker compose version
docker info
```

**권한 오류가 날 때** · 실행기에서 현재 사용자로 Docker를 호출합니다. 공용 PC는 관리자가 지정한 Docker 사용 계정을 이용합니다. 개인 PC에서 관리자와 동등한 권한을 허용하는 경우에만 아래 명령으로 그룹에 추가합니다. 로그아웃 후 다시 로그인하고 `docker info`를 확인합니다. [Docker 그룹의 권한과 설정](https://docs.docker.com/engine/install/linux-postinstall/)

```bash
sudo usermod -aG docker "$USER"
```

### 수업 전 이미지 준비

로그인 후에는 실습 폴더로 돌아옵니다. 다음 명령은 고정 버전의 공식 API 서버와 대시보드 이미지를 미리 내려받습니다. 한국어 화면은 저장소에 포함돼 별도 Node.js 설치가 필요 없습니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
ROS_DOMAIN_ID=19 docker compose -f web/compose.yaml pull
bash check_setup.bash full
```

Gazebo를 생략한 PC는 마지막 줄을 `bash check_setup.bash web`으로 바꿉니다.

**첫 실행** · [전체 실습 순서표](PRACTICE.md)에서 첫 주행부터 진행하거나 아래 두 방법 중 하나로 4대 화면을 엽니다. 동시에 실행하면 웹 포트가 겹칩니다.

| 원하는 화면 | 실행 명령 |
|---|---|
| Gazebo + 한국어 화면 + 공식 웹 | `bash gazebo.bash 4` |
| 기본 모의 주행 + 한국어 화면 + 공식 웹 | `source ./env.bash` 실행 후 `python3 demo.py --robots 4 --web` |

`READY`와 로봇 이름이 보이면 **[한국어 관제 화면 열기](http://localhost:3019/)** → **교차 주행 시작**을 누릅니다. [공식 웹](http://localhost:3000/robots)에서는 통로 점유자와 대기자를 확인합니다. 종료는 실행 터미널에서 **Ctrl+C**입니다. [Gazebo 사용법](GAZEBO.md) · [웹 사용법](web/README.md)

## 6. 기록 재생

그래픽 화면이 있는 Ubuntu PC라면 1절에서 받은 파일로 진행할 수 있습니다. ROS, Docker, Gazebo 설치를 생략합니다.

```bash
sudo apt install python3 python3-yaml python3-tk
bash check_setup.bash replay
python3 view.py --replay example --speed 3
```

창을 닫고 `python3 report.py example`을 실행하면 저장된 2대 실습의 완료 건수와 대기 시간을 볼 수 있습니다.

## 7. 실물 장비

**기존 설치를 갱신하는 경우** Pi와 관제 PC 모두 19강 브랜치를 갱신한 뒤 아래 명령을 한 번 실행합니다. 새 터미널에서 [기체 이름을 선택](NAV2.md#2-각-pi와-nav2-시작)합니다.

```bash
cd ~/waffle_mpx
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install --packages-select turtlebot3_manipulation_bringup
source src/tools/lyrical_env.bash
ros2 launch turtlebot3_manipulation_bringup robot.launch.py --show-args | grep robot_name
```

실물 실습의 설치 범위와 모의 실습의 설치 범위가 다릅니다. 로봇이 네 대라면 Pi 쪽 작업만 네 번 반복합니다.

| 장치 | 설치 순서 | 설치 후 확인 |
|---|---|---|
| 관제 PC 1대 | 1~3절 → 아래 Nav2·RViz → 워크스페이스 빌드. 공식 웹을 쓰면 5절도 진행 | `bash check_setup.bash nav2` |
| 각 Waffle의 Pi | 1~2절 → 워크스페이스 빌드 → [장치와 펌웨어 준비](../../README.md#실물-기동과-펌웨어) | `bash check_setup.bash pi` |

**관제 PC**에서 [Nav2](https://docs.nav2.org/getting_started/index.html)와 ROS 액션, 위치 변환 패키지를 설치합니다.

```bash
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup \
  ros-lyrical-nav2-msgs ros-lyrical-tf2-ros-py ros-lyrical-tf2-ros ros-lyrical-rviz2
```

**관제 PC와 각 Pi**에서 [저장소의 빌드 절차](../../docs/install.md#2-클론과-빌드)를 진행합니다. 이미 1절에서 받은 소스를 사용합니다. `rosdep`이 패키지 선언을 따라 추가 의존성을 설치합니다. 빌드는 `src`의 상위 폴더에서 실행합니다.

```bash
sudo apt install build-essential cmake ros-dev-tools
source /opt/ros/lyrical/setup.bash
cd ~/waffle_mpx
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  sudo rosdep init
fi
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro lyrical -y
colcon build --symlink-install --parallel-workers 2 --cmake-args -DBUILD_TESTING=OFF
source src/tools/lyrical_env.bash
cd src/lessons/19-open-rmf
```

위 터미널에서 PC는 `bash check_setup.bash nav2`, Pi는 `bash check_setup.bash pi`를 실행한 다음 [실물 연결과 지도 보정](NAV2.md)으로 이동합니다. 관제용 도메인은 29, 각 Pi와 해당 Nav2는 51~54 예시를 사용합니다. 실제 주행 전에는 1대부터 위치와 연결을 확인합니다. 한국어 버튼 화면은 시뮬레이션 전용입니다.

## 8. 설치 문제 해결

| 증상 | 확인할 내용 |
|---|---|
| `Unable to locate package ros-lyrical-…` | `. /etc/os-release`, `echo "$VERSION_CODENAME"`, `apt-cache policy ros-lyrical-ros-base` 순서로 확인합니다. 24.04라면 NVIDIA의 `ubuntu/main` 등록 여부도 확인합니다. |
| `No module named rmf_adapter` 또는 `gz` | 실습 폴더에서 `source ./env.bash`를 실행하고 `command -v python3`로 시스템 Python을 쓰는지 확인합니다. 다른 PC의 캐시를 복사하면 Python 버전이 달라질 수 있습니다. |
| `gz: command not found` 또는 GUI가 열리지 않음 | 4절 설치와 `gz sim --versions`를 확인합니다. 원격 터미널이라면 그래픽 세션이 있는 PC에서 실행합니다. |
| `docker info` 또는 `docker compose` 실패 | 5절에서 데몬 상태, 계정 권한, Compose 플러그인 순으로 확인합니다. `docker-compose` 단독 명령과 `docker compose`의 동작은 다릅니다. |
| 웹 화면이 열리지 않음 | `ss -ltn \| grep -E ':(3000\|3019\|8000) '`으로 포트를 확인합니다. 기존 세션이 있으면 그 화면을 사용합니다. 3019는 모의 모드와 `--web`을 함께 선택해야 열립니다. |
| `turtlebot3_manipulation_bringup`을 찾지 못함 | 빌드가 끝났는지 확인하고 새 실물용 터미널에서 `source ~/waffle_mpx/src/tools/lyrical_env.bash`를 실행합니다. |
