# 19강 실습 순서 · Waffle 한 대에서 네 대까지

**실습 목표**는 같은 작업을 누가 맡았는지, 누가 통로를 먼저 쓰는지, 실제로 어느 로봇이 움직였는지를 각각 확인하는 것입니다. 기본 실습은 PC에서 끝낼 수 있습니다. 실물은 마지막 단계에서 별도로 진행합니다.

| 순서 | 할 일 | 다음으로 넘어가는 기준 |
|---|---|---|
| [1. 세팅](#1-세팅) | 실습 폴더, 설치 상태, 터미널 준비 | 설치 확인 통과 |
| [2. 설정](#2-설정) | 대수, 도메인, 좌표와 역할 확인 | 지도에서 출발점과 목적지를 짚을 수 있음 |
| [3. 첫 주행](#3-첫-주행) | 1대 지정 주행과 복귀 | 1대가 목적지에 갔다가 출발점으로 돌아옴 |
| [4. 교차 주행](#4-교차-주행) | 2대로 통로 관찰 후 4대로 확대 | 점유자와 대기자를 구분하고 모두 도착 |
| [5. 자동 배정](#5-자동-배정) | 같은 4건을 1~4대로 반복 | 회차별로 완료 4/4와 대기 시간 기록 |
| [6. 튜닝](#6-튜닝) | 고정한 2대에서 직진·회전 조건을 각각 변경 | 기준과 변경 결과를 같은 지표로 비교 |
| [7. 보고 지연](#7-보고-지연) | 4초간 위치 보고 보류 | 위치 오차와 작업 ID 유지 확인 |
| [8. 실물 전환](#8-실물-전환) | Nav2 위치 추정, 지도 보정, 1대부터 주행 | 통로 진입과 완전 이탈, 취소 및 정지 확인 |
| [9. 종료와 복구](#9-종료와-복구) | 결과 보관과 정상 종료 | 회차별 기록으로 판단 근거 설명 |

**처음 4대 화면을 열었다면** [한국어 관제](http://localhost:3019/)에서 **교차 주행 시작 → 4건 완료 → 출발점 복귀 → 누적 8건 완료 → 자동 배정 → 누적 12건 완료**를 한 번 경험합니다. 이미 출발점에서 8/8이면 자동 배정부터 진행합니다. 이 순서는 화면을 익히는 용도입니다. 시간과 처리량을 비교할 때는 매번 새로 실행합니다.

## 1. 세팅

새 PC라면 [설치 가이드 1~5절](INSTALL.md)을 먼저 진행합니다. 아래 경로는 기본 클론 위치입니다. 다른 위치에 받았으면 `feature/lesson19-open-rmf` 브랜치의 `lessons/19-open-rmf`로 이동합니다.

**터미널 A · 실습 실행** — 실행 중인 세션이 있다면 같은 PC에서 또 켜지 않습니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
git status -sb
source ./env.bash
bash check_setup.bash full
```

**터미널 B · 작업 요청과 기록 확인** — 웹 버튼만 쓰는 회차에도 결과를 확인할 때 유용합니다. 새 터미널을 열 때마다 실행합니다.

```bash
cd ~/waffle_mpx/src/lessons/19-open-rmf
source ./env.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=19 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

A와 B는 같은 ROS 도메인과 RMW 구현을 사용합니다. 기존 설정에 다른 RMW가 지정돼 있다면 A에서도 위와 같은 `RMW_IMPLEMENTATION`을 지정합니다. `LOCALHOST`는 PC 안에서 진행하는 실습용입니다.

| 준비하는 화면 | 확인할 항목 |
|---|---|
| [한국어 실습 화면](http://localhost:3019/) | 작업 요청, 위치, 누적 완료, 통로 C 점유자 |
| [공식 Robots](http://localhost:3000/robots) | `Mutex Groups`의 `Locked`와 `Waiting` |
| [공식 Tasks](http://localhost:3000/tasks) | 작업 ID, 담당 로봇, 상태, 취소 |
| Gazebo 창 | 차체의 이동, 회전, 진입과 이탈 |
| A의 콘솔 | `READY`, `TASK`, `MUTEX`, `LOG` 뒤의 저장 경로 |

**한 작업은 한 곳에서 한 번만 요청합니다.** 버튼을 눌렀다면 같은 내용의 터미널 명령은 생략합니다. 중복 요청은 서로 다른 작업 ID를 생성합니다.

## 2. 설정

처음에는 기본값으로 진행합니다. 변경할 항목은 대수뿐입니다.

| 설정 | 기본값 | 의미 |
|---|---|---|
| `bash gazebo.bash N` | `N` 생략 시 4 | Gazebo·한국어 화면·공식 웹을 함께 실행. 1~4 중 선택 |
| `python3 demo.py --robots N` | `N` 옵션 생략 시 2 | 기본 모의 주행. `--web`은 웹을, `--gazebo`는 물리 시뮬레이션을 추가 |
| `--domain` | 19 | A에서 바꾼 경우 B의 `ROS_DOMAIN_ID`도 변경 |
| [graph.yaml](config/graph.yaml) | L1, m 단위 | 출발 4곳, 목적지 4곳, 두 입구와 양방향 차선 |
| [fleet.yaml](config/fleet.yaml) | `waffle` | 로봇별 출발점과 RMF 계획에 쓰는 속도·크기 |

```text
 home1    goal2                       goal1    home2
      ＼    │                           │    ／
        west  ═══════ 통로 C ═══════  east
      ／    │                           │    ＼
 home3    goal4                       goal3    home4
```

- 1·3번은 서쪽에서 동쪽으로, 2·4번은 동쪽에서 서쪽으로 건넙니다. 지정 주행에서는 `waffle1`이 `goal1`로 갑니다. `goal1`은 동쪽에 있습니다.
- 작업 요청은 `task.py` 또는 웹이 만듭니다. 자동 배정에서는 디스패처가 입찰을 받고 플릿 어댑터가 로봇별 비용을 계산합니다. `mutex: C`는 공용 구간의 통행권을 조정합니다. 구간 주행은 모드별 구동부가 수행합니다.
- 기본 모의 주행은 평면에서 이동을 계산합니다. Gazebo는 바퀴와 바닥의 접촉을 계산하고 월드 좌표를 보고합니다. 실물에서는 Nav2와 위치 추정을 사용합니다. Gazebo에서의 성공만으로 실물 주행을 판단할 수 없습니다.

## 3. 첫 주행

**A**에서 1대를 띄우고 `READY gazebo waffle1`을 기다립니다. 창이 열려도 첫 위치 보고와 등록에는 시간이 걸립니다.

```bash
bash gazebo.bash 1
```

**B**에서 1번 로봇을 직접 지정합니다. 한국어 화면에서 **교차 주행 시작**을 눌러도 출발점에서 같은 목적지로 갑니다.

```bash
python3 task.py patrol goal1 --robot waffle1
```

1. `queued`는 접수입니다. Tasks에 표시된 전체 작업 ID와 담당 로봇을 확인합니다.
2. Gazebo에서 `home1 → west → east → goal1` 순서로 이동하고, 지도에서도 위치가 바뀌는지 봅니다. 회전 중에는 좌표 변화가 작을 수 있습니다.
3. `completed`, 1/1, 목적지 정지를 확인한 뒤 **출발점 복귀**를 누르거나 B에서 `python3 task.py home 1`을 실행합니다.
4. 누적 2/2와 `home1` 복귀를 확인합니다. A에서 **Ctrl+C**로 종료합니다. 다음 회차는 새로 시작합니다.

**취소를 익히는 별도 회차**에서는 1대에 이동을 요청한 뒤 Tasks에서 취소합니다. CLI를 쓰면 B에서 `python3 task.py cancel 작업ID`의 마지막 인수를 전체 ID로 바꿉니다. 목표가 사라지고 차체가 멈추는지 확인합니다. 취소가 포함된 기록은 성능 비교에서 제외합니다.

## 4. 교차 주행

**2대부터 시작합니다.** A에서 `bash gazebo.bash 2`를 실행합니다. 두 대가 모두 준비되면 **교차 주행 시작**을 한 번 누릅니다. CLI로는 B에서 `python3 task.py cross 2`를 사용합니다.

![Gazebo에서 한 대가 노란 통로에 진입하고 다른 로봇들이 대기하는 모습](web/gazebo.png)

| 관찰 순간 | 화면에서 확인할 내용 |
|---|---|
| 처음 배정 | 1번은 `goal1`, 2번은 `goal2`를 맡음 |
| 진입 전 | Robots → Mutex Groups에서 C의 점유자 한 대와 대기자 확인 |
| 통과 중 | 노란 구간 안에 두 차체가 동시에 들어가는지 Gazebo에서 관찰 |
| 권한 인계 | 점유자가 바뀐 시점과 다음 로봇이 실제로 진입한 시점을 구분 |
| 완료 | 2/2 확인 후 복귀. 누적 4/4에서 출발 위치 확인 |

작업을 맡은 로봇이 `WORKING`으로 표시돼도 통행권을 기다릴 수 있습니다. 점유자는 실제 진입 전에 정해질 수 있습니다. 먼저 가는 로봇 번호를 정답으로 외우지 않습니다.

**4대로 확대합니다.** A에서 종료한 뒤 `bash gazebo.bash 4`로 시작합니다. **교차 주행 시작**으로 4/4, **출발점 복귀**로 8/8까지 진행합니다. 각 시점마다 누가 C를 점유했으며 누가 대기했는지 한 줄씩 적습니다. 두 대가 같은 좁은 구간에 동시에 들어가면 시뮬레이션을 중지하고 그래프와 월드가 일치하는지 확인합니다.

## 5. 자동 배정

**담당자 비교** · 4대가 출발점에 있을 때 **자동 배정**을 누릅니다. Tasks에서 `goal1`을 누가 맡는지 앞선 지정 주행과 비교합니다. 자동 배정은 목적지마다 하나씩 독립된 작업 네 건을 요청합니다. 한 로봇이 여러 건을 맡을 수 있습니다.

**대수 효과 비교** · 기본 모의 모드에서 매 회차 새로 시작합니다. 웹을 함께 쓰려면 모든 회차에 `--web`을 동일하게 적용합니다. 다음 예시는 터미널 전용입니다.

```bash
# A — 첫 회차는 1대. 다음 회차마다 2, 3, 4로 바꿉니다.
python3 demo.py --robots 1
```

```bash
# B — 매번 READY 후 동일한 명령을 한 번만 실행합니다.
python3 task.py workload
```

- 매번 **4건이 모두 완료될 때까지** 기다립니다. 다른 작업이나 복귀 명령을 추가하지 않습니다.
- A에서 Ctrl+C로 종료하고 B에서 `python3 report.py`로 결과를 적습니다. 다음 대수로 바꾸면 모든 로봇이 다시 초기 위치에서 시작합니다.
- `cross 1`과 `cross 4`는 요청 수가 다릅니다. 처리량 비교에는 항상 `workload`를 씁니다. `patrol goal1 goal2 goal3 goal4`는 로봇 한 대가 여러 곳을 방문하는 한 건이므로 실험 조건이 달라집니다.
- **자동 배정이 항상 통로를 건너는 것은 아닙니다.** 같은 쪽 로봇이 일을 맡으면 이동 거리가 줄어듭니다. 대수뿐 아니라 배정 결과와 C 점유 순서도 같이 기록합니다.

## 6. 튜닝

먼저 **2대, 기본 모의 모드, 동일한 네 작업**을 기준으로 잡습니다. 다음 세 가지 조건에서 한 번에 한 항목만 바꿉니다.

| 조건 | `linear` [m/s, m/s²] | `angular` [rad/s, rad/s²] | 볼 것 |
|---|---|---|---|
| 기준 | `[0.22, 0.4]` | `[0.7, 1.0]` | 기본 완료 시간과 대기 |
| 직진만 감속 | `[0.16, 0.4]` | `[0.7, 1.0]` | 이동 시간과 통행권 보유 시간 |
| 회전만 감속 | `[0.22, 0.4]` | `[0.5, 1.0]` | 입구·출구에서 방향을 바꿀 때의 지연 |

**A에서 모의 실습용 사본을 만듭니다.** 실습 폴더에서 처음 한 번 실행합니다. 이 사본은 기본 모의 모드 전용이고, 원본 설정과 실물 설정은 그대로 유지됩니다.

```bash
source ./env.bash
lab=$(mktemp -d "$HOME/waffle19-tuning.XXXXXX")
cp -R config ./*.py "$lab/"
cd "$lab"
cp config/fleet.yaml baseline.yaml
echo "$lab"
```

**기준 회차** · A에서 다음 명령을 실행합니다. B는 1절의 터미널 B를 그대로 사용합니다.

```bash
python3 demo.py --robots 2
```

**세 회차 공통** · A에 `READY mock waffle1 waffle2`가 나오면 B에서 `python3 task.py workload`를 한 번 실행합니다. 4건 완료 후 A에서 Ctrl+C를 누릅니다. **결과 확인도 사본이 있는 A에서** 진행합니다.

```bash
python3 report.py
```

**직진 감속 회차** · A에서 기준 파일을 읽어 직진 값만 바꿉니다. 같은 요청과 결과 확인 절차를 반복합니다.

```bash
if [[ "$PWD" == "$lab" && -f baseline.yaml ]]; then
  sed 's/linear: \[0\.22, 0\.4\]/linear: [0.16, 0.4]/' baseline.yaml > config/fleet.yaml
  grep -E 'linear:|angular:' config/fleet.yaml
  python3 demo.py --robots 2
else
  echo '사본을 만든 터미널 A에서 실행하세요.'
fi
```

**회전 감속 회차** · A에서 다시 기준 파일을 읽어 회전 값만 바꿉니다. 직진 값은 0.22로 돌아옵니다.

```bash
if [[ "$PWD" == "$lab" && -f baseline.yaml ]]; then
  sed 's/angular: \[0\.7, 1\.0\]/angular: [0.5, 1.0]/' baseline.yaml > config/fleet.yaml
  grep -E 'linear:|angular:' config/fleet.yaml
  python3 demo.py --robots 2
else
  echo '사본을 만든 터미널 A에서 실행하세요.'
fi
```

세 회차를 모두 마치면 `cp baseline.yaml config/fleet.yaml`로 사본을 복원합니다. `$lab/runs`에 결과가 남습니다. 다음 실습은 원래 저장소의 `lessons/19-open-rmf`로 돌아와 진행합니다.

### 설정을 해석하는 법

| 항목 | 이 실습에서의 적용 범위 |
|---|---|
| `limits.linear[0]`, `limits.angular[0]` | RMF 계획과 기본 모의·Gazebo 구동부가 함께 참조합니다. 실물의 주행 한계는 Nav2와 하드웨어 설정에서 별도로 확인합니다. |
| 각 배열의 두 번째 값 | RMF의 가속도 계획값입니다. 모의 코드가 이 값으로 바퀴 가속을 직접 제어하지는 않습니다. |
| `profile.footprint` 0.32, `vicinity` 0.50 | RMF 계획에 쓰는 반경 예시입니다. 통과를 쉽게 만들려고 실제 크기보다 줄이지 않습니다. |
| `max_merge_waypoint_distance` 0.35, `max_merge_lane_distance` 0.4 | 보고 위치를 그래프 점·차선에 연결할 때 쓰는 거리입니다. 도착 허용 오차와 구분합니다. |
| `publish_fleet_state` 5.0 | RMF 플릿 상태 발행 빈도입니다. CSV는 약 10Hz로 기록되며 발행 빈도를 높여도 측위 오차가 줄지는 않습니다. |
| [Gazebo 구동부](gazebo_robot.py) | 목표점과 0.035m 이내, 목표 방향과 0.04rad 이내에서 구간이 끝납니다. `mutex: C`와 양방향 차선은 세 회차 모두 유지합니다. |

한 조건에서 완료 시간이 줄어도 대기가 특정 로봇에 몰리거나 취소·실패가 늘면 원인을 먼저 살핍니다. 결과가 비슷하면 각 조건을 여러 번 반복해 중앙값과 범위를 비교합니다.

### 실제로 얻은 모의 실습 결과

아래는 이 저장소의 `workload`를 기본 모의 모드에서 실행한 결과입니다. 조건마다 4건 모두 완료된 **한 회차**를 기록했습니다. 서로 다른 로컬 ROS 도메인에서 회차를 병행했습니다. 처음에 준비 상태에 진입하지 못한 2대 조건 두 건은 요청 전 종료하고 별도 도메인에서 다시 실행했습니다. [조건별 측정값과 담당 로봇 CSV](example/workload.csv)를 열어 비교하세요.

| 대수 | 직진 m/s | 회전 rad/s | 완료 시간 | 처리량 건/분 | 전체 WAIT 합계 | 한 대의 최대 누적 WAIT |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.22 | 0.7 | 123.9초 | 1.94 | 3.3초 | 3.3초 |
| 2 | 0.22 | 0.7 | 68.1초 | 3.53 | 18.0초 | 16.9초 |
| 3 | 0.22 | 0.7 | 75.4초 | 3.18 | 55.1초 | 27.9초 |
| 4 | 0.22 | 0.7 | 67.6초 | 3.55 | 75.8초 | 37.2초 |
| 2 | 0.16 | 0.7 | 87.1초 | 2.76 | 22.0초 | 21.1초 |
| 2 | 0.22 | 0.5 | 74.5초 | 3.22 | 21.1초 | 19.0초 |

**읽는 법** · 이 실행에서 2대와 4대의 완료 시간 차이는 0.5초였지만, 전체 대기 합계는 18.0초에서 75.8초로 늘었습니다. 여러 로봇이 동시에 기다린 시간도 각각 더하므로 합계는 완료 시간보다 길 수 있습니다. 3대 회차에서는 서쪽의 1번이 동쪽 `goal3`을 맡았습니다. 2대 회차에서는 같은 목표를 동쪽의 2번이 맡았습니다. 이동 경로와 통행권 기록을 대조해 시간 차이가 어디에서 생겼는지 확인합니다. 한 회차만으로 최적 대수를 결정하지 않습니다.

**튜닝 해석** · 2대일 때 세 조건의 담당 로봇은 같습니다. 2번이 `goal1·goal3`, 1번이 `goal2·goal4`를 맡았습니다. 직진만 낮춘 회차는 기준보다 19.0초, 회전만 낮춘 회차는 6.4초 더 걸렸습니다. 실제 로봇의 권장 속도는 이 수치로 정하지 않습니다.

## 7. 보고 지연

이 실험은 **기본 모의 모드**에서만 실행합니다. Gazebo 회차를 종료하고 A와 B 모두 원래 실습 폴더로 돌아옵니다.

```bash
# A
source ./env.bash
python3 demo.py --robots 2 --drop-once waffle1
```

```bash
# B — 1절의 모의 도메인 설정 후, READY가 나오면 실행
python3 task.py cross 2
python3 view.py
```

1. 1번이 처음 전진할 때 4초간 위치 보고를 멈춥니다. 실선 원은 마지막 보고 위치, 점선 원은 모의 구동부의 위치입니다.
2. `GAP` 직전과 직후에 `states.csv`의 `task`와 `robot`을 비교합니다. 같은 작업 ID를 다른 로봇에 중복으로 넘기지 않았는지 확인합니다.
3. 직진 속도 상한을 0.22m/s로 두면 4초 동안 이동할 수 있는 거리는 최대 0.88m입니다. 이 값에는 측위 오차가 포함되지 않습니다. 보고가 끊겼다는 사실만으로 통로가 비었다고 판단할 수 없습니다.
4. 2건이 완료되면 뷰어를 닫고 A를 종료한 뒤 `python3 report.py`에서 GAP과 최대 위치 차이를 확인합니다.

놓친 장면은 `python3 view.py --replay example --speed 1`로 다시 봅니다. 기본 제공 기록의 측정값은 `python3 report.py example`로 확인합니다.

## 8. 실물 전환

**여기부터는 실제 장비가 움직일 수 있습니다.** 모의 세션을 종료하고, 앞서 변경한 모의 실습용 사본을 닫습니다. 현장 정지 담당자와 장비별 정지 수단을 먼저 확보합니다. 실물 주행은 현장에서 별도로 검증해야 합니다.

### 8-1. 배치와 지도

아래 도메인은 1팀 예시입니다. [팀별 도메인 설정](../../docs/real_robots.md#2-팀-번호와-기체-이름) 후 각 Pi에서 Nav2를 켜고 노트북에서 관제와 RViz2를 실행합니다.

| 순서 | 작업 | 통과 기준 |
|---|---|---|
| ① 장비 준비 | [관제 PC와 각 Pi 설치](INSTALL.md#7-실물-장비), 팔 접기, 전원·배터리·바퀴·라이다 확인 | 드라이버를 찾고 현장에서 즉시 정지시킬 수 있음 |
| ② 도메인 설정 | 관제 PC의 RMF는 29, Pi 1과 해당 Nav2·RViz는 51, 나머지는 52·53·54 | 각 도메인에서 자기 로봇만 보임. 모의용 `LOCALHOST` 설정 해제 |
| ③ 지도 마련 | [한 대로 지도 작성·저장](../../README.md#주행과-조작) 후 Cartographer 종료. 기존 현장 지도가 있으면 동일한 YAML과 이미지 사용 | 모든 Nav2의 `map` 원점, 방향, 해상도가 일치 |
| ④ 위치 추정 | [Pi·Nav2·RViz 실행](NAV2.md#2-각-pi와-nav2-시작) 후 RViz에서 **2D Pose Estimate** | `bt_navigator`가 active, 목표 서버 한 개, 벽과 스캔이 정렬됨 |
| ⑤ 경로 설정 | [경로 그래프 만들기](NAV2.md#3-현장의-좌표로-경로-만들기)에서 `lab.site.yaml`의 10개 좌표 측정 | 통로 양 끝에 차체가 완전히 빠질 공간이 있고 계획 경로가 다른 쪽으로 우회하지 않음 |
| ⑥ 단독 확인 | RMF 연결 전에 한 대씩 RViz에서 짧은 이동과 취소 확인 후 출발점에 배치 | 차체 정지와 목표 종료를 확인. 관제 중에는 별도 RViz Goal이나 텔레옵 사용 중지 |

### 8-2. 실물 튜닝 순서

실물에서는 **위치 추정 → 차체 크기와 장애물 여유 → 실제 속도 → 도착 판정 → RMF 통행 순서** 순서로 확인합니다. [Nav2 설정 파일](../../turtlebot3_manipulation_bringup/config/nav2.yaml)과 [하드웨어 제어기](../../turtlebot3_manipulation_bringup/config/hardware_controller_manager.yaml)의 아래 숫자는 저장소의 기본값입니다.

| 관찰한 현상 | 먼저 확인할 항목 | 확인 방법 |
|---|---|---|
| 지도와 위치가 어긋남 | `map → base_link`, AMCL 초기 자세, 시계 | 정지한 차체의 스캔과 벽이 일치하는지 확인하고 RViz에서 초기 자세를 다시 맞춤 |
| 좁은 길을 통과하지 못함 | 앞뒤 돌출부를 포함한 local/global `footprint`, 양쪽 `inflation_radius` 0.70m | 실제 점유 영역과 경로 여유를 확인. 통행을 강제하려고 차체 크기를 축소하거나 충돌 감시를 끄지 않음 |
| 이동이 지나치게 빠르거나 불안정함 | MPPI `FollowPath.vx_max` 0.26m/s, `wz_max` 1.9rad/s, 속도 평활기 `max_velocity` [0.26, 0, 1.82], 하드웨어 상한 | 한 대에서 현장 허용 속도와 정지 거리를 확인. RMF 설정만 바꾸면 실제 속도 제한을 보장할 수 없음 |
| 도착 처리가 이르거나 제자리 회전이 반복됨 | `general_goal_checker.xy_goal_tolerance` 0.25m, `yaw_goal_tolerance` 0.25rad | 위치 오차와 방향 오차를 분리 기록하고, 목표 성공 시 차체가 C에서 완전히 벗어났는지 확인 |
| 다음 로봇이 너무 일찍 접근함 | `west`·`east` 좌표, 실제 주행 궤적과 정지 위치, C 점유 상태 | 다중 주행을 멈추고 한 대의 진입·이탈 경로부터 다시 측정 |

로봇 도메인의 터미널에서 실제 적용값을 읽습니다. 예시는 1번입니다. 다른 로봇은 해당 도메인 번호로 바꿉니다.

```bash
source ~/waffle_mpx/src/tools/lyrical_env.bash
unset ROS_AUTOMATIC_DISCOVERY_RANGE ROS_LOCALHOST_ONLY
export WAFFLE_TEAM=1
source ~/waffle_mpx/src/tools/waffle_env.bash waffle1
ros2 lifecycle get /bt_navigator
ros2 action info /navigate_to_pose
ros2 param get /controller_server FollowPath.vx_max
ros2 param get /controller_server general_goal_checker.xy_goal_tolerance
ros2 param get /velocity_smoother max_velocity
ros2 run tf2_ros tf2_echo map base_link
```

마지막 명령은 연속 출력이므로 확인 후 Ctrl+C로 끝냅니다. 변경이 필요하면 차체를 정지시키고 관제와 Nav2를 종료한 뒤 원본 설정을 백업합니다. 한 항목만 바꾸고 필요하면 `~/waffle_mpx`에서 `colcon build --symlink-install --packages-select turtlebot3_manipulation_bringup`을 실행합니다. 환경을 다시 읽고 Nav2를 기동해 적용값과 한 대의 거동을 대조합니다. 결과가 악화되면 원래 값으로 복원하고 다시 확인합니다.

세부 기준은 Nav2 Lyrical의 [튜닝 안내](https://docs.nav2.org/lyrical/configuration_and_development/tuning_guide/), [MPPI 제어기](https://docs.nav2.org/lyrical/configuration_and_development/configuration_guide/controller_plugins/mppi_controller/configuring_mppic/), [속도 평활기](https://docs.nav2.org/lyrical/configuration_and_development/configuration_guide/core_servers/configuring_velocity_smoother/), [도착 판정](https://docs.nav2.org/lyrical/configuration_and_development/configuration_guide/core_servers/controller_server/controller_server_plugins/simple_goal_checker/)에서 확인합니다.

### 8-3. 관제 연결과 주행 승인

**새 RMF용 터미널 세 개**를 열고 [실물 관제 환경 설정](NAV2.md#4-주행-없이-확인한-뒤-한-대부터-실행)을 각각 적용합니다. 세 터미널은 모두 29번 도메인입니다. 51~54번에서 실행 중인 Nav2는 그대로 둡니다.

1. **B에서 읽기 전용 확인** · `python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml`을 실행합니다. 목표 전송 없이 종료됩니다. `map`과 `age`를 확인합니다. 주행 허용 시 `home_error`는 0.35m 이내여야 하며, 이 수치만으로 위치가 맞다고 판단하지 않습니다.
2. **A에서 코어 기동** · `ros2 launch "$PWD/core.launch.py"`를 실행합니다.
3. **B에서 주행 허용** · 현장 확인 후에만 `python3 fleet.py --mode nav2 --names waffle1 --graph lab.site.yaml --enable-motion`을 실행합니다. 이때부터 관제 요청이 실제 이동으로 이어질 수 있습니다.
4. **C에서 1대 주행** · `READY nav2 waffle1` 확인 후 `python3 task.py cross 1`을 한 번 실행합니다. 실제 정지와 통로 이탈을 확인한 뒤 복귀 경로가 비었을 때 `python3 task.py home 1`을 사용합니다.
5. **2대 → 3대 → 4대** · 각 회차를 끝내고 모두 출발점에서 정지한 뒤 B를 종료합니다. 다음 회차마다 B의 읽기 전용 확인과 주행 허용에서 `--names`에 1번부터 순서대로 이름을 추가하고, C에서는 해당 대수로 `cross`를 요청합니다. 한 대라도 위치가 불안정하면 대수를 늘리지 않습니다.

실물의 웹 사용은 [공식 웹 분리 실행](web/README.md#실물-또는-분리-실행)을 따릅니다. 한국어 버튼 화면은 모의 실습용입니다.

## 9. 종료와 복구

| 상황 | 조치 |
|---|---|
| 모의 실습 완료 | 마지막 완료와 정지를 확인하고 A에서 Ctrl+C. `demo.py`가 자신이 시작한 Gazebo·코어·웹을 종료합니다. |
| `READY`가 나오지 않음 | 아직 작업을 보내지 않습니다. 콘솔의 첫 오류, 중복 코어, Docker와 포트를 확인하고 해당 회차만 종료한 뒤 한 세션씩 다시 시작합니다. |
| `READY`인데 작업 응답이 없음 | B의 `ROS_DOMAIN_ID`, `RMW_IMPLEMENTATION`, 통신 범위를 A와 맞춥니다. `ros2 topic echo /fleet_states --once`로 대수를 확인하고 기존 작업 목록을 먼저 확인합니다. |
| 통로 대기가 길어짐 | `ros2 topic echo /mutex_group_states --once`와 Robots의 Locked·Waiting을 봅니다. 정상 대기와 위치 보고 누락을 구분합니다. |
| 실물 정상 종료 | 각 목표 종료와 정지 확인 후 어댑터 B → 코어 A → 각 Nav2 → 각 Pi 순서로 닫습니다. 별도로 띄운 웹은 관제 터미널에서 `docker compose -f web/compose.yaml down`으로 종료합니다. |
| 실물 통신 두절·위치 불명 | 취소가 전달됐다고 가정하지 않습니다. 현장 담당자가 정지 상태를 확보하고 추가 진입을 막습니다. 통로, 기존 목표와 위치를 확인한 다음 [복구 절차](NAV2.md#5-취소종료복구)로 돌아갑니다. |

### 결과를 기록하는 법

A의 `LOG` 뒤에 표시된 회차 폴더를 적어 둡니다. `python3 report.py`는 해당 실습 폴더의 가장 최근 회차를 읽습니다. 특정 회차만 보려면 아래 첫 줄에서 예제 경로 대신 기록한 폴더를 넣습니다.

```bash
run=example
python3 report.py "$run"
python3 view.py --replay "$run" --speed 3
```

- `tasks.csv`에서 **고유 작업 ID**와 `completed`를 셉니다. 상태 전환 한 줄을 한 작업으로 세지 않습니다.
- `states.csv`에서 위치, 단계, 목표, 보고 경과 시간, C 점유자를 확인합니다. `WAIT`에는 통로 대기 외에 구간 전환과 재계획도 포함됩니다. `claimant_C`는 참가자 번호이므로 시작 콘솔에서 로봇 이름과 대응시킵니다.
- 처리량은 **완료 건수 × 60 ÷ 첫 작업 상태부터 마지막 완료까지의 초**입니다. 같은 실행에 복귀나 긴 설명 시간이 들어갔다면 그 기록은 대수 비교에서 제외합니다. `report.py`는 변경한 속도 설정을 보관하지 않으므로 실습 기록에 따로 적습니다.

| 모드·대수 | 직진·회전 | 요청 | 완료/요청 | 시간·건/분 | 가장 오래 기다린 로봇·초 | 관찰과 다음 변경 |
|---|---|---|---|---|---|---|
| 기본 모의 2대 | 0.22 / 0.7 | workload | 4/4 | 68.1초 · 3.53 | 1번 · 16.9초 | 동일 조건에서 직진 속도만 변경 |
| | | | | | | |
