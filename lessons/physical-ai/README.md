# Physical AI 학생 실습

19~26강과 모듈 04~07의 **코드 실습 40개**입니다. 먼저 오류가 있는 함수를 실행하고 직접 수정합니다. 영상 없이도 148개 기본 시험과 추가 입력 실험을 실행할 수 있습니다. ROS 2와 GPU는 기본 과제에 필요하지 않습니다.

**20강** · [비용 함수 코드 실습](guides/20.md)을 마친 뒤 [ROS 2·Gazebo 실행 순서](../20-task-allocation/README.md)에 따라 Waffle 네 대의 지정 배정과 자동 배정을 비교하세요. ROS 2가 없는 PC에서도 저장된 두 회차의 기록을 분석할 수 있습니다.

**Isaac Sim 실습** · [로봇으로 집고 운반하기](isaac/README.md)에서 Waffle의 집게, 후진 속도, 내려놓는 시점을 직접 구현하세요. 별도 GPU 환경이 필요합니다. 아래 40개 과제와 독립적으로 실행할 수 있습니다.

## 처음 받기

[Python 3.10 이상](https://www.python.org/downloads/)을 준비하세요. 추가 패키지는 필요 없습니다. Git이 없으면 [Git 설치 안내](https://git-scm.com/downloads)를 참고하세요. 작업 폴더에서 터미널을 열고 다음 명령을 한 번 실행합니다.

```bash
git clone --depth 1 -b feature/lesson19-open-rmf https://github.com/SpartaPA/waffle-mpx-lyrical.git
cd waffle-mpx-lyrical/lessons/physical-ai
```

다른 실습은 번호만 바꾸세요. 예를 들어 04-06은 `python3 lab.py 04-06`입니다. Windows에서는 `python3` 대신 `py -3`을 쓰세요.

```bash
python3 --version
python3 verify.py
python3 lab.py 19
```

1. **첫 실행**에서 '수정 필요'가 표시됩니다. 모의 기록 42.015초에서 두 로봇을 모두 주행으로 판정하는 이유를 찾으세요.
2. **직접 구현**합니다. 편집기에서 `work/19.py`의 `# TODO` 아래를 수정하고 저장하세요. 함수 이름과 매개변수, 시험 파일은 유지하세요.
3. **재실행**합니다. `python3 lab.py 19`를 다시 실행하면 기존 코드를 유지한 채 기댓값과 비교합니다. `results/19.html`을 열면 시작 코드, 내 코드, 기대값과 수정 내역이 나옵니다.
4. **추가 실험**을 합니다. `work/19.json`의 WAIT를 DRIVE로 바꾸고 출력을 예측한 다음 명령을 다시 실행하세요. 자유 입력은 기본 시험에 영향을 주지 않습니다.
5. **제출**할 파일은 `work/19.py`, `work/19.json`, `results/19.json`입니다. 결과가 달라진 이유도 한 줄 덧붙이세요. `work`와 `results`는 Git 추적에서 제외됩니다.

`python3 lab.py`는 전체 목록을 보여 줍니다. 종료 코드는 0이면 기본 시험 통과, 1이면 수정 필요, 2이면 실행 또는 입력 오류입니다. 초기화하려면 작성한 파일을 다른 폴더에 옮기고 실행합니다. `starter`는 원본 보관용입니다. 기본 시험 통과 후에는 직접 만든 예외 입력도 확인하세요.

- Git 없이 시작할 때는 [실습 브랜치 ZIP](https://github.com/SpartaPA/waffle-mpx-lyrical/archive/refs/heads/feature/lesson19-open-rmf.zip)을 내려받아 전부 풀고 `lessons/physical-ai`에서 위 Python 명령을 실행합니다. 상대 경로를 사용하므로 폴더 전체를 함께 두세요.
- 로컬 파일에서 미디어 재생이 제한되면 실습 폴더에서 `python3 -m http.server 8019 --bind 127.0.0.1`을 실행하고 [실습 화면](http://127.0.0.1:8019/)을 여세요. Windows에서는 `py -m http.server 8019 --bind 127.0.0.1`을 쓸 수 있습니다. 종료는 Ctrl+C입니다.

## 19강에서 이미 받은 경우

기존 저장소에서 아래를 실행하세요. 수업에서 기본으로 사용한 경로는 `~/waffle_mpx/src`입니다. 직접 수정한 파일이 있으면 먼저 변경 사항을 따로 보관하세요.

```bash
git status --short --branch
git fetch origin +refs/heads/feature/lesson19-open-rmf:refs/remotes/origin/feature/lesson19-open-rmf
git switch feature/lesson19-open-rmf
git pull --ff-only
```

갱신 후 `lessons/physical-ai`에서 위 Python 명령을 실행합니다. 기본 브랜치인 `main`에는 이 실습이 없습니다. 브랜치 전환이나 갱신이 되지 않으면 비어 있는 다른 폴더에서 처음 받기 절차를 사용하세요.

## 산업 현장과 추가 실험

[산업 현장 8곳과 장면 32개 비교 PDF](industry/gallery.pdf)에서 공정별 네 가지 조건과 실행 명령을 한 장씩 확인하세요.

[산업 현장 8곳과 장면 32개](industry/README.md)에서 공정별 물체를 확인합니다. `index.html`에서 실습을 선택하면 산업 공정과 실습 방법이 나옵니다.

```bash
python3 factory.py smt --view occlusion --spacing 0.38
python3 lab.py 19 --log ../19-open-rmf/example/states.csv
```

첫 명령은 전자 조립 작업대의 물체 간격을 38 cm로 바꿔 `results/smt_occlusion_0.380.usda`를 만듭니다. Isaac Sim에서 열고 /World/StudyCamera를 선택하세요. 두 번째는 **직접 고친 함수**로 19강 주행 기록 전체를 다시 판정해 `results/19-replay.csv`를 만듭니다. 실물 제어 명령은 보내지 않습니다.

### 데이터의 범위

- 19·26강은 [Open-RMF 모의 실행 기록](../19-open-rmf/example/states.csv)을, 20강은 [물체 목록의 질량](물체%20목록.csv)을, 07-08은 [기존 정책의 8회 평가](../../learning/color-heldout-8601.json)를 활용합니다. 나머지 시험 입력과 추가 경계 사례는 수업용으로 설계했습니다.
- 시스템별 핵심 기능을 작은 함수로 구현합니다. 07-04에서는 선형 행동 정책을 학습하고 07-05에서는 GAIL의 판별기 한 단계만 다룹니다. 실제 ROS 노드, 장비, Isaac Sim 연동은 해당 환경에서 별도로 확인합니다.

## 선택 활동과 기록

1. **1~6팀** 중 소속 팀을 고르고 **실습 선택**에서 실습 번호를 찾으세요. 해당 경로, 물체 또는 사진이 열립니다.
2. 기준 조건을 먼저 기록하고 한 번에 한 가지 조건을 바꿔 보세요. **참고 영상**에서 해당 장면을 멈추고 **현재 시각 적기**를 누르면 관찰 시각을 남길 수 있습니다.
3. **실습 기록**에 바꾼 조건, 관찰한 사실, 판단 근거를 적습니다. 여러 실습에서 같은 사진을 쓰더라도 기록은 팀과 실습 번호별로 구분됩니다.
4. **결과 CSV 저장**으로 관찰표를 받고 **이어하기 파일 저장**으로 JSON을 보관합니다. 다른 PC에서는 **불러오기**로 JSON을 선택하세요. 기록은 브라우저와 파일 위치에 따라 달라집니다. 다른 팀과 자동 동기화되지 않습니다.

[실습지 40쪽](worksheets.pdf) · [실습 화면 사용 순서](practice.pdf)

### 사용할 자료

|메뉴|무엇을 확인하나요?|
|---|---|
|01 외형과 환경 · 02 선택과 보류|72개 외형 조건을 비교한 뒤 후보가 하나, 여러 개, 없는 경우를 구분합니다.|
|03 주행 경로 · 04 영상 분석|기본 통로, 우회, 진입로 차단 장면과 실습 영상 10편에서 관찰 시각을 기록합니다.|
|05 3D 물체|물체 16종을 네 작업대에서 비교합니다. Isaac Sim에서 장면 16개를 열 때는 `scenes`와 `models`의 상대 경로를 유지하세요.|
|06 품질 검사|사진 18장에 첫 판정을 내립니다. 결함 위치 자료가 있는 6장에서는 마스크를 확인합니다.|
|07 시험 기록 · 08 결과 비교|모의 시험과 실물 주행을 구분해 기록하고, 응답 수와 관찰 근거를 대조합니다.|

브라우저에서는 장면과 녹화 자료를 분석합니다. 로봇을 직접 움직이려면 [19강 Open-RMF](../19-open-rmf/README.md)와 [설치 가이드](../19-open-rmf/INSTALL.md)를 따르세요. 기존 ROS 작업 공간이 있다면 그 경로를 유지하세요.

## 03 다중 로봇 조정 및 협업

|실습 가이드|실습 화면|
|---|---|
|[19강 다중 로봇 시스템의 역할](guides/19.md)|03 주행 경로|
|[20강 Task Allocation과 비용 함수](guides/20.md)|05 3D 물체|
|[21강 부하 분산과 재배정](guides/21.md)|[터틀봇 4대와 Gazebo](../21-reassignment/README.md)|
|[22강 V2V 상태 공유 프로토콜](guides/22.md)|[Gazebo 네 대의 실시간 상태 공유와 통신 장애](../22-v2v/README.md)|
|[23강 Formation과 분리·합류](guides/23.md)|[Gazebo 네 대의 편대 목표 계산과 합류 판정](../23-formation/README.md)|
|[24강 교통 예약과 교착 해소](guides/24.md)|03 주행 경로|
|[25강 HITL·복구·감사 로그](guides/25.md)|06 품질 검사|
|[26강 협업 KPI 비교 실험](guides/26.md)|03 주행 경로|

## 04 물류·공정 자동화 프로젝트

|실습 가이드|실습 화면|
|---|---|
|[04-01 요구사항과 성공 조건](guides/04-01.md)|05 3D 물체|
|[04-02 3D 비전과 카메라 보정](guides/04-02.md)|05 3D 물체|
|[04-03 좌표 변환과 물체 자세](guides/04-03.md)|05 3D 물체|
|[04-04 Pick-and-Place 상태 기계](guides/04-04.md)|05 3D 물체|
|[04-05 SLAM 지도와 Localization](guides/04-05.md)|03 주행 경로|
|[04-06 Nav2 경로와 장애물 회피](guides/04-06.md)|03 주행 경로|
|[04-07 비전·주행·조작 통합](guides/04-07.md)|05 3D 물체|
|[04-08 공정 평가와 rosbag 재현](guides/04-08.md)|06 품질 검사|

## 05 디지털 트윈 기반 통합 대시보드

|실습 가이드|실습 화면|
|---|---|
|[05-01 디지털 트윈의 범위](guides/05-01.md)|05 3D 물체|
|[05-02 WebGL과 Three.js 구성](guides/05-02.md)|05 3D 물체|
|[05-03 ROS 좌표와 3D 화면 매핑](guides/05-03.md)|05 3D 물체|
|[05-04 실시간 스트리밍과 신선도](guides/05-04.md)|06 품질 검사|
|[05-05 배터리·부하·작업효율](guides/05-05.md)|06 품질 검사|
|[05-06 이상 감지와 원격 제어](guides/05-06.md)|06 품질 검사|
|[05-07 대시보드 통합과 부하 시험](guides/05-07.md)|06 품질 검사|
|[05-08 운영 화면 검증과 인계](guides/05-08.md)|06 품질 검사|

## 06 로봇 운영 최적화 RobotOps

|실습 가이드|실습 화면|
|---|---|
|[06-01 RobotOps와 운영 계약](guides/06-01.md)|06 품질 검사|
|[06-02 로그·메트릭·트레이스](guides/06-02.md)|06 품질 검사|
|[06-03 비용·지연·성공률 평가](guides/06-03.md)|06 품질 검사|
|[06-04 안정화와 장시간 시험](guides/06-04.md)|06 품질 검사|
|[06-05 장애 주입과 복구](guides/06-05.md)|06 품질 검사|
|[06-06 페일오버와 제어권](guides/06-06.md)|05 3D 물체|
|[06-07 HITL 승인과 감사](guides/06-07.md)|06 품질 검사|
|[06-08 운영 대시보드와 리포트](guides/06-08.md)|06 품질 검사|

## 07 Digital Twin & AI 모델 학습 및 검증

|실습 가이드|실습 화면|
|---|---|
|[07-01 프로젝트 범위와 기준선](guides/07-01.md)|04 영상 분석|
|[07-02 Isaac Sim 공장 트윈 설계](guides/07-02.md)|05 3D 물체|
|[07-03 시연 데이터와 에피소드](guides/07-03.md)|05 3D 물체|
|[07-04 Behavior Cloning 기준선](guides/07-04.md)|05 3D 물체|
|[07-05 GAIL의 원리와 비교](guides/07-05.md)|05 3D 물체|
|[07-06 최신 행동 정책 확장](guides/07-06.md)|05 3D 물체|
|[07-07 Sim-to-Real 갭 분석](guides/07-07.md)|05 3D 물체|
|[07-08 전체 통합과 최종 리포트](guides/07-08.md)|04 영상 분석|

## 자료 확인과 출처

`lessons/physical-ai`에서 `python3 verify.py`를 실행하면 파일 누락, 손상, 실습별 경로를 확인할 수 있습니다. Python 표준 라이브러리만 사용합니다.

[물체 목록](물체%20목록.csv) · [파일별 원본과 체크섬](SOURCES.csv) · [출처와 사용 조건](licenses/출처%20안내.txt)

InSpatio R2S2R의 물체와 Amazon Science RobustAD의 검사 사진에는 CC BY 4.0이 적용됩니다. 영상과 직접 만든 수업 자료의 출처는 별도 안내에 표시했습니다.
