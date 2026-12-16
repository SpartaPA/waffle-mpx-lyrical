# Isaac Sim에서 Waffle로 물체를 집고 운반하기

학생이 [시작 코드](starter.py)의 세 함수를 완성합니다. 로봇팔이 작업대에서 물체를 집고 차체가 후진합니다. 초록색 구역 위에서 집게를 열고 팔을 회수하세요. **기본 미션은 8 g 택배 상자를 든 채 차체를 x = −0.52 m까지 후진시키는 것**입니다. 0.52 m는 시작 원점에서 목표까지의 거리입니다. 집을 때 차체가 조금 밀리므로 물체를 든 상태의 실제 주행 거리는 더 짧을 수 있습니다.

[택배 상자 실행 영상](evidence/parcel/run.mp4) · [알루미늄 캔 실행 영상](evidence/can/run.mp4) · [실행 기록과 시험 조건](evidence/README.md) · [산업 현장 목록](../industry/README.md)

| 작업대에서 택배 상자 집기 | 캔을 잡은 채 후진하기 | 초록 구역에 캔 내려놓기 |
|---|---|---|
| ![택배 상자와 그리퍼](evidence/parcel/lift.jpg) | ![캔을 든 Waffle](evidence/can/drive.jpg) | ![집게를 열고 회수한 모습](evidence/can/placed.jpg) |

## 1. 한 번만 준비하기

이 실습은 Linux에서 Isaac Sim 6.1을 실행할 수 있는 NVIDIA RTX PC 한 대를 씁니다. Waffle Pi와 OpenMANIPULATOR-X의 [변환된 로봇 모델](assets/scene.usda)을 함께 제공합니다. ROS, colcon, Isaac Lab, 실물 기체, 학습 가중치는 필요 없습니다. 인터넷은 저장소와 패키지를 처음 받을 때 사용합니다.

### 터미널 1 · 코드 받기

새 폴더에서 시작할 때 실행하세요.

```bash
git clone --depth 1 --branch feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
cd waffle-mpx-lyrical/lessons/physical-ai
```

이미 19강 실습 브랜치를 받았다면 대신 해당 저장소에서 `git status -sb`로 브랜치와 수정 파일을 확인하고 `git pull --ff-only`를 실행하세요. 이후 `cd "$(git rev-parse --show-toplevel)/lessons/physical-ai"`로 이동합니다.

### 터미널 1 · Isaac Sim 설치

같은 PC에 `~/isaacsim6_venv`가 준비돼 있다면 버전 확인부터 시작하세요. 새 설치에는 Python 3.12와 venv가 필요합니다. NVIDIA 라이선스가 표시되면 내용을 확인하고 진행하세요. 첫 실행은 확장 패키지 다운로드와 셰이더 컴파일로 시간이 더 걸릴 수 있습니다. [저장소 설치 문서](../../../docs/install.md#5-isaac-sim과-isaac-lab-설치)

```bash
nvidia-smi
python3.12 -m venv ~/isaacsim6_venv
~/isaacsim6_venv/bin/python -m pip install --upgrade pip
~/isaacsim6_venv/bin/python -m pip install 'isaacsim[all,extscache]==6.1.0.0' --extra-index-url https://pypi.nvidia.com
```

버전을 확인하고 학생 파일을 만드세요. 새 터미널을 열면 `SIM` 변수도 다시 지정합니다.

```bash
SIM="$HOME/isaacsim6_venv/bin/python"
"$SIM" -c 'from importlib.metadata import version; print(version("isaacsim"))'
python3 isaac/run.py --init
"$SIM" isaac/run.py --task pick --show
```

처음 실행하면 상자가 놓인 작업대가 열립니다. 시작 코드는 집기를 끝내지 못해 `RETRY`가 표시됩니다. 창을 생략하려면 `--show`를 빼세요. 시뮬레이터는 한 번에 하나만 실행합니다.

## 2. 학생이 코드 수정하기

터미널 1에서 아래 명령을 순서대로 실행합니다. 편집기는 `work/isaac_pick.py`를 열어 둡니다. 터미널을 하나 더 쓰려면 같은 `lessons/physical-ai` 폴더에서 `nano work/isaac_pick.py` 또는 `code work/isaac_pick.py`로 여세요. 파일을 저장하고 같은 명령을 다시 실행하면 됩니다. `--init`을 다시 실행해도 기존 코드는 유지됩니다.

### 미션 A · 두 손가락으로 집어 올리기

```bash
"$SIM" isaac/run.py --task pick --show
```

첫 실행은 물체를 들지 못해 `RETRY`가 나옵니다. `pick(step)`은 잡을 높이에서 얼마나 위에 있을지와 집게를 닫을지를 반환합니다. 1스텝은 시뮬레이션 시간 0.25초입니다. `ramp(step, 10, 9)`는 10에서 0이고 19에서 1이며 그 사이를 일정하게 증가시킵니다.

1. 처음에는 물체 위 61 mm에서 접근하고 10~19스텝에 내립니다.
2. `closed`를 21스텝부터 참으로 두세요. 닫기 명령 뒤 실제 집게가 좁아지는 시간을 줍니다.
3. `above`에 36스텝부터 9스텝 동안 0에서 61 mm까지 증가하는 항을 더합니다. 단위는 m입니다.
4. 다시 실행해 `picked`가 참인지 봅니다. `left_N`, `right_N`은 각 손가락과 하중 사이에 작용하는 접촉력의 크기입니다.

### 미션 B · 집게를 유지한 채 바퀴로 이동하기

```bash
"$SIM" isaac/run.py --task drive --show
```

`drive(error_x, y, yaw)`에서 선속도 `speed`를 구현합니다. `error_x = 목표 x − 현재 x`입니다. 목표가 뒤에 있으므로 처음에는 음수입니다. 속도를 ±0.092 m/s 이내로 제한하세요. 오차가 5 mm 미만이면 실행기가 두 바퀴를 정지시킵니다. 속도와 회전이 모두 0이면 그 자리에서 운반을 평가합니다.

주행 중 팔은 마지막 관절 목표를 유지합니다. 바퀴 간격은 0.288 m, 반지름은 0.033 m입니다. 좌우 각속도는 `(v − 0.144ω) / 0.033`, `(v + 0.144ω) / 0.033`입니다. `v_cmd`와 실제 위치 `base_x`를 비교하세요. 바퀴가 미끄러지면 명령한 속도와 실제 속도가 달라집니다.

### 미션 C · 목표 안에 조심스럽게 놓기

```bash
"$SIM" isaac/run.py --show
```

`place(step)`에서 `align`은 수평 정렬, `lower`는 하강, `retreat`은 팔 회수의 진행률입니다. 처음에는 8스텝에서 공중에 물체를 놓칩니다. 0~10스텝에 목표 위로 옮기고, 11~25스텝에 바닥까지 내리세요. 하강 완료 두 스텝 뒤에 `closed`를 거짓으로 바꾸고 38~47스텝에 팔을 회수합니다. `step`은 각 단계에서 다시 0으로 시작합니다.

**제출물** · `work/isaac_pick.py`, 성공 및 실패 실험의 `result.json`과 `trace.csv`, 두 실행이 처음 달라진 시각과 이유를 제출합니다. 이어서 물체, 무게, 거리 중 하나를 바꿔 재시험하세요. 수정 파일과 실행 기록은 Git에서 자동 제외됩니다.

## 3. 공정, 질량, 거리 바꾸기

`--site`로 산업 현장을, `--part`로 왼쪽부터 1~4번 물체를 고릅니다. [학생 화면](../index.html)에서도 공정과 물체를 고르면 실행 명령이 표시됩니다. 미리보기에서 선택한 조도, 가림 등은 정적 작업대 비교에만 쓰입니다.

| 공정 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| `parcel` 택배 | 소형 택배 | 완충 봉투 | 보냉 상자 | 합포장 상자 |
| `machine` 가공 | 단차 축* | 플랜지* | 풀리* | 금속 블록 |
| `smt` 전자 | 제어 기판* | 릴레이 모듈* | 센서 보드* | 전원 모듈* |
| `dairy` 음료 | 우유병 | 주스병 | 알루미늄 캔 | 종이팩 |
| `pharma` 의약품 | 갈색 시약병 | 블리스터 팩* | 바이알 | 약품 상자 |
| `auto` 자동차 | 휠 허브* | 스프링* | 오일 필터 | 브레이크 디스크* |
| `battery` 배터리 | 원통형 셀* | 각형 셀* | 파우치 셀* | 버스바* |
| `recycle` 재활용 | 세제 용기 | 음료 캔 | 폐지 묶음 | 플라스틱 병 |

별표(*)가 붙은 15종은 부품을 얹은 20 mm 사각 지그를 집습니다. 부품과 지그가 한 강체로 움직입니다. 나머지 17종은 몸통을 20 mm 크기의 상자 또는 원통으로 근사해 직접 집습니다. 병뚜껑, 라벨, 날카로운 모서리와 같은 세부 형상은 시각화용입니다. 크기와 질량은 작은 집게에 맞춘 수업용 값입니다. 배경 컨베이어와 설비는 시각화용이고, 실제 집는 물체 한 개는 앞쪽 검은 작업대 위에 있습니다.

```bash
"$SIM" isaac/run.py --show --site dairy --part 3
"$SIM" isaac/run.py --show --site battery --part 2 --grams 12 --distance 0.60
```

- `--grams`는 물체와 지그를 합한 질량입니다. 기본 8 g, 입력 범위 3~20 g입니다.
- `--distance`는 시작 원점에서 차체가 후진할 목표 거리입니다. 기본 0.52 m, 입력 범위 0.45~0.75 m입니다. 도착 구역도 함께 옮겨집니다.
- **튜닝 순서** · 집게를 닫는 시점, 상승 높이, 후진 속도, 하차 시점을 하나씩 바꾸세요. 예를 들어 이득을 줄인 뒤 목표 근처에서 차체가 어떻게 움직이는지 살펴보세요. 모든 입력 조합의 성공을 보장하지 않습니다.

## 4. 판정 원리와 디버깅

시뮬레이터가 알려 주는 물체의 초기 좌표와 차체 위치를 사용합니다. [역기구학](../../../sim/color_teacher.py)으로 네 관절의 목표 각도를 구해 구동기에 전달합니다. 양쪽 손가락에는 마찰 패드가 있습니다. 주행 중에는 두 바퀴에만 속도를 명령합니다. 하중은 중력, 마찰, 충돌에 따라 움직이며 집게에 고정하지 않습니다. 물체를 카메라로 검출하거나 실물 로봇을 제어하는 과정은 포함하지 않습니다.

| 단계 | 통과 조건 | 실패하면 볼 열 |
|---|---|---|
| `pick` | 집기를 마칠 때 상승 ≥ 25 mm, 손끝과 중심 거리 ≤ 26 mm, 양쪽 접촉력 각각 > 0.01 N인 상태로 0.25초 이상 유지 | `lift_m`, `tip_gap_m`, `left_N`, `right_N` |
| `drive` | 들고 있는 동안 차체와 하중이 각각 목표 거리에서 70 mm를 뺀 값 이상 후진합니다. 이 구간의 90% 이상 양쪽이 접촉하고, 끝에서 차체 오차가 x축 12 mm, y축 40 mm 이내여야 합니다. | `base_x`, `base_y`, `load_x`, `v_cmd` |
| `full` | 하중 중심이 바닥에서 20 mm 이내일 때 초록 구역 안에서 열고 팔을 회수합니다. 70 mm 정사각형 안에서 하중 전체가 0.5초 이상 안정적으로 멈춰야 합니다. | `opening`, `inside`, `load_z`, `speed_m_s`, `angular_rad_s` |

안정 상태에서는 중심 높이가 10 ± 3 mm이고 선속도는 0.012 m/s 미만, 각속도는 0.20 rad/s 미만입니다. 물체가 회전해도 바깥으로 나가지 않도록 3차원 외접 상자를 바닥에 투영해 확인합니다. [채점 코드](grade.py) · [시뮬레이션 제어 루프](exercise.py)

### 터미널 2 · 실행 기록 확인

실행마다 `results/isaac/시각` 폴더에 제출용 `policy.py` 사본, 매 스텝의 물리 상태 `trace.csv`, 판정 `result.json`을 남깁니다. 명령 주기는 0.25초이고 기본 장면은 초당 60회 물리 상태를 기록합니다. 고정된 폴더 이름이 필요하면 아래 명령에서 `--out` 뒤에 **새 이름**을 지정하세요. 기존 결과가 있으면 덮어쓰지 않습니다.

```bash
cd "$(git rev-parse --show-toplevel)/lessons/physical-ai"
~/isaacsim6_venv/bin/python isaac/run.py --record --out results/first-carry
python3 isaac/replay.py results/first-carry
python3 isaac/replay.py isaac/evidence/parcel isaac/evidence/can
```

`--record`는 ffmpeg가 설치되어 있을 때 `run.mp4`도 만듭니다. Ubuntu에서는 `sudo apt install ffmpeg`로 설치할 수 있습니다. `replay.py`는 저장된 물리 기록을 다시 채점합니다. 물리 시험은 `run.py`로 실행하세요.

- `RETRY`가 나오면 첫 실패 단계의 함수부터 고치세요. 집기에 실패하면 주행을 건너뛰고, 주행에 실패하면 하차를 건너뜁니다.
- `isaacsim`을 찾을 수 없으면 터미널의 Python 경로와 가상환경을 확인하세요. `--show` 창이 뜨지 않으면 GPU 드라이버와 그래픽 세션을 확인한 뒤 우선 창 없이 실행하세요.
- `PASS`는 해당 단계까지 통과했다는 뜻입니다. 예를 들어 `--task pick`에서는 운반과 하차가 채점되지 않습니다. `run.py`의 종료 코드는 통과 0, 동작 재시도 1, 설정 또는 실행 오류 2입니다.
- 다른 파일로 재시험하려면 `--policy results/first-carry/policy.py`를 사용하세요. Python 파일은 프로그램으로 실행되므로 직접 작성하거나 검토한 파일만 선택하세요.

## 5. 로봇 모델 출처와 다시 만드는 방법

[로봇 원본](../../../turtlebot3_manipulation_description/package.xml)은 ROBOTIS의 Apache 2.0 패키지입니다. 이 저장소의 URDF와 메시를 [scene.py](../../../sim/scene.py)로 변환한 기본 전방 D435 모델을 사용했습니다. 장면에서 불필요한 렌더 설정을 제거하고 로봇을 상대 경로로 연결해 [압축 USD](assets/waffle.usdc)로 담았습니다. [라이선스](../../../LICENSE)

모델을 다시 만들 때만 설치 문서의 URDF 내보내기와 장면 생성을 진행하세요. 별도 OpenUSD Python 환경에서 `python pack.py ~/waffle_mpx/simulation /tmp/waffle-class`를 이 폴더에서 실행합니다. `--scene /tmp/waffle-class/scene.usda`로 시험하세요. 다른 카메라 장착 위치나 관절 형상에는 별도 보정이 필요합니다.
