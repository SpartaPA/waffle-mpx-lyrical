# 19강 · Open-RMF Web

**처음 실행할 때는 [설치 가이드 1~5절](../INSTALL.md#1-저장소-받기)부터 진행하세요.** `env.bash`는 `feature/lesson19-open-rmf` 브랜치의 [19강 폴더](../env.bash)에 포함돼 있습니다. 웹 폴더보다 한 단계 위에서 불러옵니다.

**한글로 조작하려면** 모의 실습에서 [한국어 실습 화면](http://localhost:3019/)을 엽니다. Gazebo와 함께 사용할 때는 [실행 안내](../GAZEBO.md)를 따릅니다. 선택한 모의 모드에 따라 `demo.py --web`이 한국어 화면도 띄웁니다. 시뮬레이션의 세 가지 작업만 받을 수 있는 로컬 화면입니다. 실물 모드에서는 이 화면을 열지 않습니다.

관제 PC의 [Robots 화면](http://localhost:3000/robots)에서 로봇별 상태와 L1 지도, 통로 C의 점유자와 대기자를 함께 봅니다. [공식 Open-RMF Web](https://github.com/open-rmf/rmf-web/tree/lyrical)의 API 서버와 데모 대시보드를 사용합니다. 두 컨테이너의 이미지 버전은 [compose.yaml](compose.yaml)에 다이제스트로 고정했습니다.

![모의 로봇 네 대가 참가한 공식 대시보드](robots.png)

## 모의 실습

### `env.bash`를 찾지 못할 때

기존 저장소에서 브랜치와 변경 사항을 확인합니다. 작업 중인 파일이 있으면 먼저 보존합니다. 이미 최신 19강 브랜치를 쓰고 있다면 아래 갱신 단계는 건너뜁니다.

```bash
cd ~/waffle_mpx/src
git status --short --branch
git fetch origin +refs/heads/feature/lesson19-open-rmf:refs/remotes/origin/feature/lesson19-open-rmf
git switch feature/lesson19-open-rmf && git pull --ff-only origin feature/lesson19-open-rmf
git ls-files --error-unmatch lessons/19-open-rmf/env.bash
```

`git pull --ff-only`로 갱신되지 않으면 기존 폴더를 보존하고 빈 폴더에 새로 받으세요. 이전에 작성한 실습 파일만 복사하세요.

`already checked out at`이 나오면 표시된 경로가 19강 저장소입니다. 그 경로에서 `git pull --ff-only origin feature/lesson19-open-rmf`를 실행하고 아래 `~/waffle_mpx/src`도 같은 경로로 바꿉니다. [다른 설치 경로와 새 PC 안내](../INSTALL.md#1-저장소-받기)

### 실행

[ROS와 Open-RMF](../INSTALL.md#2-ros-2-lyrical)를 설치하고 [Docker와 웹 설치](../INSTALL.md#5-docker와-웹)를 진행합니다. Docker 명령을 실행할 수 있는 계정에서 시작합니다. 최초 실행에는 이미지 다운로드 시간이 필요합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
bash check_setup.bash web
docker compose version
docker info
python3 demo.py --robots 4 --web
```

1. `READY mock waffle1 waffle2 waffle3 waffle4`가 보이면 [Robots](http://localhost:3000/robots)를 엽니다. 로봇 4대가 각각 자기 `home`에 있는지 확인합니다.
2. **NEW TASK → Patrol**에서 `Place Name`에 `goal2`와 `goal1`을 차례로 선택합니다. `Loops`를 1로 두고 **Submit Now**를 누릅니다. 자동 배정을 보려면 로봇을 지정하지 않습니다. **실물 모드에서 이 버튼은 실제 주행을 요청합니다.**
3. [Tasks](http://localhost:3000/tasks)에서 생성된 작업 ID, 담당 로봇, 진행 단계를 확인합니다. [Map](http://localhost:3000/)에서 휠로 확대하고 드래그로 이동합니다. 지도 그림은 현재 그래프를 그린 도식입니다. 실물의 벽과 장애물은 RViz에서 확인합니다.
4. 통로 경쟁을 재현하려면 위 작업과 별도 회차에서 [터미널 B 설정](../README.md#2-첫-실습은-터미널-두-개로-시작하기) 후 `python3 task.py cross 4`를 실행합니다. **Robots → Mutex Groups**에서 C의 `Locked`와 `Waiting`을 비교합니다. `WORKING`은 작업을 수행 중이라는 뜻이고 실제로 차체가 움직이는지는 지도와 현장에서 확인합니다.
5. `demo.py` 터미널의 **Ctrl+C**로 종료합니다. 웹 DB는 메모리에만 남습니다. 수업 기록은 [runs 폴더의 CSV](../README.md#4-기록-읽기와-문제-해결)로 확인합니다.

`--robots 2 --drop-once waffle1 --web`으로 실행하면 상태 보고 누락을 함께 실습할 수 있습니다. 웹에는 RMF가 아는 상태가 표시됩니다. 보고가 누락된 동안의 모의 구동부 위치는 `python3 view.py`에서만 비교할 수 있습니다.

## 실물 또는 분리 실행

[실물 연결 안내](../NAV2.md)를 먼저 따라 로봇별 Nav2와 출발 위치를 확인합니다. `demo.py`는 모의 전용입니다. **기존 코어와 어댑터를 중복 실행하지 말고** 실물 안내의 A, B 실행 명령을 아래 명령으로 바꿉니다. 모든 명령은 `lessons/19-open-rmf`에서 실행합니다.

```bash
# 관제용 터미널 A, B, C마다
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ../../tools/waffle_env.bash rmf
```

```bash
# A
docker compose -f web/compose.yaml up -d --wait
ros2 launch "$PWD/core.launch.py" web:=true
```

```bash
# B에서 읽기 전용 확인
python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml
# 현장 점검 후에만 주행 허용
python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml --web --enable-motion
```

C 또는 웹에서 한 번만 요청합니다. 실물 주행 중에는 수업 담당자 한 명이 요청과 취소를 관리합니다. 작업을 종료하고 정지를 확인한 뒤 B와 A를 순서대로 닫고 아래 명령으로 웹도 종료합니다.

```bash
docker compose -f web/compose.yaml down
```

## 연결 구조와 점검

| 구간 | 연결 방식 |
|---|---|
| 브라우저 | `http://localhost:3000`에서 대시보드, `http://localhost:8000/docs`에서 API 확인 |
| 코어와 어댑터 | 디스패처와 어댑터가 `ws://127.0.0.1:8000/_internal`로 상태를 보냄 |
| 지도 | [web_map.py](../web_map.py)가 선택한 경로의 `L1`을 관제 도메인의 `/map`에 `BuildingMap`으로 게시. `west`와 `east`는 목적지 목록에서 제외 |
| 작업과 통로 | API가 관제 도메인의 RMF 작업 요청·응답과 통로 상태 토픽에 연결 |

- 데모 로그인은 수업용입니다. API와 화면은 루프백에 바인딩합니다. 인증 없이 사용할 수 있는 이 구성을 외부 네트워크에 공개하지 않습니다. 도메인 번호 자체는 접근 권한을 제한하지 않습니다.
- 지도·로봇·통로 상태는 기본 구성에서 볼 수 있습니다. 미래 궤적 표시를 추가하려면 `ros-lyrical-rmf-visualization-schedule`을 설치하고 A의 실행 명령 끝에 `trajectories:=true`를 붙입니다. 이 선택 서버는 TCP 8006을 모든 인터페이스에서 열 수 있어 격리된 실습망에서만 사용합니다.
- 지도만 비어 있으면 A와 B의 도메인과 RMW, Docker의 `ROS_DOMAIN_ID`를 확인합니다. A에 `web:=true`, B에 `--web`이 모두 필요합니다. 도메인이나 RMW를 바꿨다면 컨테이너도 다시 만듭니다. API 서버는 강의와 같은 시스템 시계를 사용하며 `/clock`을 기다리지 않습니다.
- `docker compose -f web/compose.yaml ps`와 `docker compose -f web/compose.yaml logs --tail 50`으로 상태를 확인합니다. 3000과 8000을 쓰는 다른 서비스가 있으면 포트 충돌을 먼저 해결합니다. 비정상 종료로 이 실습 컨테이너가 남았다면 같은 도메인을 설정하고 `docker compose -f web/compose.yaml down`을 실행합니다.
- [dashboard.sh](dashboard.sh)는 고정한 공식 데모 번들의 화면 배율, 로봇 기호 크기, Robots 화면 배치, Patrol 메뉴를 컨테이너 안에서 조정합니다. 이미지를 교체할 때는 [공식 예제 구성](https://github.com/open-rmf/rmf-web/blob/lyrical/packages/rmf-dashboard-framework/examples/demo/main.tsx)과 함께 조정 부분을 점검합니다.
