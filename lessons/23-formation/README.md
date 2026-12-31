# 23강 터미널별 실행 가이드 · Gazebo 편대 주행

20~22강의 `arena_1216_final` 경기장에서 터틀봇 4대가 각자 경로를 따라 합류 지점에 도착한 뒤 홈으로 복귀합니다. **한 팀은 Ubuntu 노트북 한 대와 Bash 창 A·B·C를 사용합니다.** 실제 기체와 라즈베리파이는 사용하지 않습니다.

- **A**는 환경 점검, Gazebo, Open-RMF와 로봇별 Nav2 4세트를 담당합니다.
- **B**는 관찰용 [한국어 상태판](http://localhost:3023/)입니다. B가 준비되면 엽니다.
- **C**에서 코드를 수정하고 주행, 판정, 복귀를 요청합니다. D는 문제가 생길 때만 엽니다.

1팀 61 · 2팀 62 · 3팀 63 · 4팀 64 · 5팀 65 · 6팀 66. 명령의 `61`을 팀 번호에 맞게 바꾸세요. 실행기가 ROS 2 환경, Fast DDS, LOCALHOST를 설정합니다. 로봇별 Nav2 도메인 81~84는 팀에 관계없이 유지합니다. 한 노트북에서는 한 회차만 실행합니다.

[학생 코드 과제](../physical-ai/guides/23.md) · [시연 영상 47초](media/demo.mp4) · [전체 저장소](https://github.com/SpartaPA/waffle-mpx-lyrical/tree/feature/lesson19-open-rmf)

![Gazebo 경기장의 네 출발점과 네 합류 지점](media/start.jpg)

## 01 · A에서 저장소와 설치 상태 확인

[실기체 설치](../../docs/real_robots.md)를 이미 마쳤다면 아래 모든 `~/waffle-mpx-lyrical` 경로를 `~/waffle_mpx/src`로 바꾸어 같은 브랜치를 사용하세요. 이 문서의 Gazebo 예제는 실물용 Nav2를 실행하지 않습니다.

이전 수업의 웹과 주행을 해당 창에서 Ctrl+C로 종료합니다. Ubuntu 그래픽 세션에서 새 터미널을 엽니다. 아래 두 경로 중 하나를 선택하세요.

### 22강까지 사용한 노트북

```bash
cd ~/waffle-mpx-lyrical
git status -sb
```

브랜치가 `feature/lesson19-open-rmf`인지 확인하고 작업 중인 변경 사항을 먼저 보존합니다. 다른 브랜치에 실습 코드를 병합하지 마세요. 실습 브랜치에서 갱신합니다.

```bash
cd ~/waffle-mpx-lyrical
git pull --ff-only origin feature/lesson19-open-rmf
```

### 처음 설치하는 노트북만

```bash
cd ~
sudo apt update
sudo apt install git
git clone --single-branch --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
```

[19강 설치 안내 2~4절](../19-open-rmf/INSTALL.md#2-ros-2-lyrical)에서 OS에 맞춰 ROS 2 Lyrical, Open-RMF, Gazebo Jetty를 설치하고 아래 패키지를 추가합니다. 이미 복제한 저장소는 다시 받지 않습니다. 이 안내에서는 저장소 루트를 `~/waffle-mpx-lyrical`로 통일합니다. Docker와 3019 웹은 필요 없습니다.

```bash
sudo apt update
sudo apt install ros-lyrical-navigation2 ros-lyrical-nav2-bringup python3-numpy python3-pil python3-yaml python3-tk
```

### 공통 확인

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash check 61
```

마지막에 `OK`가 나오는지 확인합니다. 이 검사는 환경과 판정 로직을 점검합니다. 학생 함수 시험은 다음 단계에서 따로 진행합니다.

## 02 · C에서 시작 코드 실행과 수정

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 23
xdg-open results/23.html
```

첫 실행은 `work/23.py`와 `work/23.json`을 만듭니다. 시작 코드는 기본 시험 1/4을 통과합니다. 기존 파일은 유지됩니다. 0°만 통과하는 이유를 찾고 90°에서 실제 출력과 기대값을 기록합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash plan 61 --starter
```

시작 코드로 계산한 네 좌표 중 어떤 자리가 일치하는지 확인합니다. `주행 보류`가 정상입니다. 이 명령으로는 로봇이 움직이지 않습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
nano work/23.py
```

`solve(leader, offset, degrees)`의 `dx, dy = u, v`를 수정합니다. `u`는 앞쪽, `v`는 왼쪽 거리이며 `a`는 라디안입니다. 두 성분을 먼저 회전시키고 마지막 줄에서 기준점을 더합니다. 단위는 m입니다. 기존 반환 형식과 소수점 넷째 자리 반올림을 유지하세요. nano에서 Ctrl+O, Enter, Ctrl+X 순으로 저장하고 나옵니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 23
xdg-open results/23.html
```

90°, 0°, −90°와 임의 각도까지 **기본 시험 4/4**를 확인합니다. 브라우저가 열려 있었다면 새로고침합니다.

## 03 · C에서 각도 바꾸기와 지도 대조

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
nano work/23.json
```

`"degrees": 90`에서 숫자만 `30`으로 바꾸고 저장합니다. 기준점에서 떨어진 거리가 유지될지 예측하세요. 이 입력은 추가 실험에만 쓰입니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/physical-ai
python3 lab.py 23
xdg-open results/23.html
```

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash plan 61 --angle 30
bash run.bash plan 61
```

`--angle`은 −180~180° 사이에서 30° 단위로 계산합니다. 30°는 미리보기 전용입니다. 기본값 90°에서 **기본 시험 4/4, 네 지점 일치, 주행 조건 충족**을 확인합니다. 이때 지도 기준점은 G1입니다. `work/23.json`의 연습용 좌표는 주행에 쓰지 않습니다.

| 기체 | Nav2 도메인 | 홈 | 합류 목표 | 목표 (x, y) m |
|---|---|---|---|---|
| waffle1 | 81 | H1 | G1 | (1.678, 1.141) |
| waffle2 | 82 | H2 | G3 | (2.458, 0.701) |
| waffle3 | 83 | H3 | G2 | (1.680, 2.360) |
| waffle4 | 84 | H4 | G4 | (2.460, 1.920) |

학생 함수가 계산한 자리가 각 등록 지점에서 1 cm 이내여야 합니다. 주행 시에는 그 지점의 이름을 Open-RMF에 전달합니다. 90°는 합류 대형의 기준각입니다. 이동 중에는 각 Nav2가 경로에 맞춰 기체 방향을 바꾸며, 로봇 간 간격은 달라집니다.

## 04 · A에서 경기장 시작

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash start 61
```

`READY gazebo waffle1 waffle2 waffle3 waffle4`와 Gazebo 화면의 네 기체를 확인합니다. A를 켜 둡니다. LOG 폴더를 기록합니다.

## 05 · B에서 상태판 시작

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash web 61
```

`READY FORMATION`이 뜨면 [localhost:3023](http://localhost:3023/)을 엽니다. **출발 전 0/4**와 네 기체의 IDLE을 확인합니다. 숫자 원은 현재 위치, 점선 원은 목표입니다. B도 켜 둡니다.

## 06 · C에서 한 번만 주행 요청

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash drive 61
```

네 도메인에서 지도·계획·제어·내비게이터가 active이고 `/navigate_to_pose` 서버가 각각 1개여야 합니다. 3·4호기는 시작 직후, 1호기는 6초, 2호기는 9초부터 요청 가능합니다. 이전 응답을 기다리면 실제 전송은 더 늦어집니다.

접수 메시지 네 건이 뜨면 B에서 분리 주행 → 합류 대기 → 합류 완료를 관찰합니다. 먼저 도착한 기체와 마지막 기체를 기록합니다. **작업 ID별 completed, 진행 중인 작업 없이 IDLE, 위치와 수신 기록이 각각 2초 이내, 목표 오차 8 cm 이하**를 모두 만족해야 도착입니다.

## 07 · C에서 합류 판정 비교

상태판이 **합류 완료 4/4**일 때 실행합니다. 각 기체의 오차와 통과 대수를 기록하세요.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash report 61
bash run.bash report 61 --cm 2
```

`--cm`은 1~15 cm 중 판정 기준만 바꿉니다. 상태판의 8 cm와 Nav2 주행 설정은 유지됩니다. 두 명령 사이에 위치가 갱신될 수 있습니다. 같은 위치로 정확히 비교할 때는 다음 단계의 저장 기록을 사용합니다.

## 08 · C에서 홈 복귀와 동일 기록 비교

기본 8 cm 기준으로 **합류 완료 4/4**를 확인하고 한 번만 요청합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash home 61
```

합류 위치가 `joined23.json`에 저장됩니다. B의 목표가 H1~H4로 바뀝니다. **복귀 완료 4/4**가 뜬 뒤 실행합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash report 61 --timeline | tee ~/23-time.txt
bash run.bash report 61 | tee ~/23-home.txt
bash run.bash report 61 --joined | tee ~/23-join-8cm.txt
bash run.bash report 61 --joined --cm 2 | tee ~/23-join-2cm.txt
```

첫 출력에는 합류 작업의 첫 underway 이후 각 completed까지 걸린 초와 완료 순서가 나옵니다. 두 번째는 현재 홈 위치입니다. 마지막 두 출력은 복귀 직전의 동일한 합류 기록입니다. 다시 실행하면 위 네 파일이 갱신되므로 다음 회차 전에 별도로 보관합니다.

## 09 · 종료와 두 번째 실험

기록을 저장한 뒤 B에서 Ctrl+C, A에서 Ctrl+C를 누르고 종료 문구를 기다립니다. C는 명령을 마치면 닫아도 됩니다. 재실험할 때는 **04와 05에서 A·B를 새로 시작**한 다음, 06의 기본 주행 대신 아래 명령 한 가지만 실행합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
bash run.bash drive 61 --delay 30
```

`--delay`는 0~60초입니다. 2호기의 요청 가능 시점을 9초에서 39초로 늦춥니다. 첫 도착과 마지막 도착의 시간 차를 기본 회차와 비교하고 07~09를 반복합니다. 같은 회차에서 두 번 주행하거나 복귀할 수 없습니다.

**제출** · `work/23.py`, `work/23.json`, `results/23.json`, 시간 기록과 판정 출력 세 개와 관찰한 내용을 제출합니다. 같은 위치에서 판정이 달라진 기체가 있다면 거리와 기준값을 함께 적으세요.

## 10 · D에서 문제 확인하기

- **A의 READY가 보이지 않음** · 이전 경기장을 종료했는지 확인하고 `bash run.bash check 61`의 첫 실패 항목을 점검합니다.
- **상태판이 열리지 않음** · B의 주소와 팀 번호를 확인합니다. `ss -lntp 'sport = :3023'`으로 기존 웹을 확인하고 본인이 켠 해당 창에서만 종료합니다.
- **주행 보류** · `--starter`를 뺀 기본 `plan`을 실행하고 90° 및 네 대응 지점을 확인합니다. `work/23.py`의 저장 여부를 확인합니다.
- **접수 후 멈춤** · 같은 명령을 반복하지 않습니다. B에서 해당 기체의 WAIT, 위치 갱신, 남은 거리를 보고 A에서 작업 ID와 오류를 확인합니다. 부분 접수 후에는 이미 보낸 요청이 진행될 수 있습니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
source ../19-open-rmf/env.bash
unset ROS_LOCALHOST_ONLY WAFFLE_NAME
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=61
/usr/bin/python3 ../20-task-allocation/check_nav2.py
```

종료한 회차는 B에 표시되었던 LOG 절대경로를 입력해 다시 읽습니다. 복귀를 요청한 회차에서만 `--joined`가 가능합니다.

```bash
cd ~/waffle-mpx-lyrical/lessons/23-formation
read -r -p 'LOG 폴더 전체 경로 입력 > ' LOG
bash run.bash report 61 --run "$LOG" --timeline
bash run.bash report 61 --run "$LOG"
bash run.bash report 61 --run "$LOG" --joined --cm 2
```
