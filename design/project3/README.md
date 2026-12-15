# 프로젝트 3 로봇팔 조립도 R6

그리퍼가 달린 손목 링크(link5)에 D435를 장착합니다. 차체 전방의 Waffle Pi 카메라는 실물에서 선택 사항이며, R6 URDF에는 해당 링크가 포함돼 있습니다. 브라켓은 그리퍼 모터 케이스의 기존 나사 두 개를 교체해 손목 상판과 함께 체결합니다. 손가락은 이 브라켓과 독립적으로 움직입니다.

![로봇팔 손목에 D435를 단 조립 모델과 브라켓 후면](wrist_assembly.png)

왼쪽은 그리퍼가 달린 로봇팔과 손목 D435, 오른쪽은 브라켓 후면입니다. 밑판 두께는 6 mm이고 양쪽 끝에 5 × 4 mm 케이블 타이 구멍이 있습니다.

## 부품과 조립 순서

| 부품 | 수량 | 설계 치수 |
|---|---:|---|
| 출력용 브라켓 | 1 | D435_R6_FDM_mm.stl, 단위 mm, 부피 19.58 cm³ |
| 케이블 타이 | 1 | 폭 2.5 mm, 브라켓 양쪽 5 × 4 mm 구멍 중 커넥터 쪽 사용 |
| 모터 쪽 나사와 평와셔 | 각 2 | M2.5 × 10 mm, 와셔 두께 0.5 mm와 외경 6 mm, 체결축 간격 16 mm |
| D435 후면 나사와 평와셔 | 각 2 | M3 × 8 mm, 와셔 두께 0.5 mm와 외경 7 mm, 체결축 간격 45 mm |

1. 전원을 끄고 손목과 상판을 받칩니다. 상판의 두 나사를 빼서 몸통 지름과 피치를 실물로 대조합니다. 원본 메시에서 몸통 지름은 약 2.48 mm입니다. 메시에는 나사산이 생략돼 있습니다.
2. 출력한 브라켓의 두 발을 상판에 얹습니다. Ø3 mm 관통 구멍 두 개가 모터의 기존 체결축과 맞고 두 발이 흔들리지 않는지 확인합니다.
3. 0.5 mm 와셔를 끼운 M2.5 나사 두 개를 위에서 넣습니다. CAD에서 모터 케이스 안으로 들어가는 길이는 2.50 mm이고 구멍 바닥까지 남는 거리는 0.50 mm입니다. 실물에서는 나사가 바닥에 먼저 닿기 전에 상판과 발이 함께 고정되는지 확인합니다.
4. D435 뒷면을 경사진 지지면 두 곳에 대고 M3 나사를 브라켓 뒤에서 넣습니다. 지지면 두께 6 mm와 와셔를 합하면 카메라 안으로 들어가는 길이는 1.50 mm입니다. 실제 와셔와 출력물 두께를 측정한 뒤 조립하세요. [D435 제조사 도면](https://www.realsenseai.com/wp-content/uploads/2025/12/RealSense-D400-Series-Datasheet-Dec-2025.pdf#page=140)
5. D435에 USB 케이블을 꽂고, 커넥터 쪽 고정부의 5 × 4 mm 구멍에 타이를 통과시켜 케이블 외피를 잡습니다. 커넥터와 타이 사이에는 여유를 두고 타이 머리는 카메라 뒤쪽으로 돌립니다. 손목 관절을 건너는 부분은 느슨한 U자로 배선합니다. 실물에서는 나사 체결 상태, 카메라 흔들림, 케이블 당김을 차례로 확인한 뒤 빈 팔을 저속으로 움직입니다. 장착 후 카메라의 실제 자세를 측정해 보정합니다.

## 손목 D435로 파지 직전 확인하기

R6에서는 손목에 D435를 고정하고 두 손가락 사이를 봅니다. [출력용 STL](D435_wrist_print_mm.stl)과 [장착 좌표](../../turtlebot3_manipulation_description/urdf/project3_cameras.xacro)는 같은 조립체를 사용합니다. 앞의 조립 순서를 마친 뒤, 차체와 빈 팔을 고정한 상태에서 먼저 카메라만 검사합니다.

**거리 설정을 바꾸는 이유**는 R6에서 파지 중심(`end_effector_link`)의 공칭 광축 깊이가 99.38 mm이기 때문입니다. D435의 기본 최소 깊이는 640×480에서 175 mm, 424×240에서 105 mm입니다. [제조사 사양서 4.6절](https://www.realsenseai.com/wp-content/uploads/2024/10/Intel-RealSense-D400-Series-Datasheet-October-2024.pdf#page=89)에 따라 해상도를 낮추고, [근거리 프리셋](../../turtlebot3_manipulation_bringup/config/d435_wrist_near.json)은 시차 탐색 시작값을 48로 옮깁니다. RGB는 손가락 양쪽을 보기 위해 1280×720으로 설정합니다. 48은 실물 시험용 시작값입니다. 배경까지 멀리 보이는 장면에서는 먼 물체가 사라지거나 거리가 잘못 표시될 수 있습니다. **차체를 정지한 상태에서 배경을 제한한 파지 시험에만 사용합니다.** [제조사의 근거리 튜닝 지침](https://dev.realsenseai.com/docs/tuning-depth-cameras-for-best-performance/)

### 1. 모터를 켜지 않고 측정

USB 3 포트에 D435 한 대만 연결하고 기존 카메라 프로세스를 종료합니다. RealSense Viewer에서 현재 설정을 저장하고 Advanced Mode 지원과 활성 상태를 확인한 뒤 Viewer를 닫습니다. 아래는 기본 클론 위치입니다. 각 터미널에서 ROS 환경을 불러오고 같은 ROS 도메인을 사용합니다.

```bash
# 카메라가 연결된 장치
cd ~/waffle_mpx
source src/tools/lyrical_env.bash
colcon build --symlink-install --packages-select turtlebot3_manipulation_bringup
source src/tools/lyrical_env.bash
cfg="$(ros2 pkg prefix --share turtlebot3_manipulation_bringup)/config"
ros2 launch realsense2_camera rs_launch.py camera_namespace:=bench camera_name:=camera \
  depth_module.depth_profile:=424,240,30 rgb_camera.color_profile:=1280,720,30 \
  enable_sync:=true align_depth.enable:=true json_file_path:="$cfg/d435_wrist_near.json"
```

로그에서 JSON 로드 성공과 실제 스트림 해상도를 확인합니다. 설정 로드 실패나 지원하지 않는 해상도 경고가 나오면 검사를 멈춥니다. [ROS 드라이버 옵션](https://github.com/realsenseai/realsense-ros)

```bash
# 관제 PC의 새 터미널
source ~/waffle_mpx/src/tools/lyrical_env.bash
ros2 run rqt_image_view rqt_image_view /bench/camera/color/image_raw
```

1. 두 손가락 끝과 파지할 표면이 RGB 화면에 함께 들어오는지 확인합니다. 손가락을 닫은 상태와 열어 둔 상태에서 각각 확인합니다. 체결부와 케이블이 시야에 걸리지 않아야 합니다.
2. 무광 기준면을 광축과 수직으로 두고 실제 깊이를 따로 측정합니다. 카메라 케이스 앞면부터 잰 거리와 광축 기준 깊이는 다를 수 있습니다. 화면에서 손가락과 배경이 섞이지 않는 표면의 픽셀을 고릅니다.
3. 아래 예시의 가로·세로 픽셀 `900 500`과 기준 깊이 `100`을 실측값으로 바꿉니다. 좌표는 원본 컬러 이미지의 왼쪽 위부터 셉니다. 물체 표면이 곡면이면 중심축보다 앞에 있으므로 위의 99.38 mm를 기준값으로 고정하지 않습니다.

```bash
# 관제 PC의 다른 터미널
source ~/waffle_mpx/src/tools/lyrical_env.bash
cd ~/waffle_mpx/src
python3 design/project3/check_wrist_depth.py 900 500 --reference-mm 100 \
  --topic /bench/camera/aligned_depth_to_color/image_raw
```

[깊이 확인 도구](check_wrist_depth.py)는 정렬된 깊이 영상만 구독합니다. 5×5 영역에서 유효한 픽셀이 20개 이상인 프레임을 셉니다. 30장 중 27장 이상 유효하고, 중앙절대편차가 3 mm 이내이며, 기준면 오차가 5 mm 이내이면 종료 코드 0입니다. 실습용 판정 기준이며 제조사 보증 오차와 구분합니다. 실제 튜브는 `--reference-mm`을 생략해 반복성을 확인할 수 있습니다. 빈 값이나 큰 오차가 계속되면 반사·투명 재질, 조명, 양쪽 적외선 시야와 실제 카메라 위치를 점검합니다. 값이 안정적이어도 물체를 잡았다고 판단할 수는 없습니다.

### 2. 로봇에 연결하고 원래 설정으로 복구

카메라 단독 실행을 종료한 뒤 실물 기동 준비를 마쳤을 때만 다음 옵션을 씁니다. 로봇 기동 시 모터에 토크가 걸립니다.

```bash
ros2 launch turtlebot3_manipulation_bringup robot.launch.py \
  mode:=hardware project3_cameras:=true wrist_near:=true
```

이때 확인 도구의 `--topic`은 생략합니다. MoveIt도 `project3_cameras:=true`를 사용합니다. `wrist_near`는 기본으로 꺼져 있으며 기본형, mock, Isaac 및 `stereo:=true`와 함께 요청하면 기동 전에 거부됩니다.

**주행에 복귀하기 전** 로봇을 정상 종료한 뒤 카메라 단독으로 기존에 저장해 둔 설정을 복원합니다. 원래 시차 시작값이 0이었다면 아래 명령으로 그 값만 복원할 수 있습니다. 옵션을 생략하는 것만으로 이전 카메라 설정이 복원됐다고 가정하지 않습니다.

```bash
cfg="$(ros2 pkg prefix --share turtlebot3_manipulation_bringup)/config"
ros2 launch realsense2_camera rs_launch.py camera_namespace:=bench camera_name:=camera \
  depth_module.depth_profile:=640,480,30 rgb_camera.color_profile:=640,480,30 \
  json_file_path:="$cfg/d435_reset_shift.json"
```

JSON 로드 성공과 기존 작업 거리에서의 깊이를 확인하고 Ctrl+C로 카메라를 종료합니다.

### 3. 실물 없이 R6 시야 확인

빌드 환경을 불러온 저장소 루트에서 아래 명령을 실행합니다. Python 의존성은 `trimesh`, `numpy`, `scipy`, `python-fcl`입니다.

```bash
out="$(mktemp -d)"
python3 tools/export_urdf.py "$out/r6.urdf" --project3-cameras
python3 design/project3/check_assembly.py "$out/r6.urdf" "$out" --sightlines
python3 -m unittest discover -s design/project3 -p 'test_wrist_depth.py'
```

R6 모델에서 손가락 개폐 위치 31개와 RGB·좌우 적외선 광학 중심 3곳을 조합해 파지 중심까지 반경 0.25 mm의 선분 주위를 검사했습니다. 총 93개 경로에서 손목, 손가락, 브라켓, 체결부에 의한 가림은 없었습니다. 시야 경계, 양산 카메라 보정값, 실제 물체 표면에서의 깊이 품질은 1단계에서 별도로 확인합니다.

## FDM 출력과 보강 치수

출력용 STL은 옆으로 눕혀 두었습니다. 이 방향에서는 밑판에서 카메라 쪽으로 이어지는 보강대의 긴 방향이 각 층의 평면에 놓입니다. 출력 높이는 82 mm이고 첫 층이 좁아 브림과 서포트가 필요합니다. STL을 슬라이서에 불러올 때 배율 100%와 저장된 방향을 유지하세요.

| 치수 | R5 | R6 |
|---|---:|---:|
| 밑판 | 4 mm | 6 mm |
| 상판에 앉는 발의 바닥에서 모터 와셔 받침까지 | 2.45 mm | 4.45 mm |
| 보강대 한 개의 폭 / 밑판에서 받치는 길이 | 4 / 8 mm | 7 / 18 mm |
| 카메라 나사 자리의 판 두께 | 4 mm | 6 mm |
| 케이블 타이 고리 두께 | 4 mm | 6 mm |

두 보강대의 아랫부분을 폭 27 mm 가로벽으로 연결했습니다. 타이 구멍 양 끝은 반지름 2 mm로 둥글게 처리했습니다. 모터와 카메라 쪽 나사 길이를 각각 2 mm 늘려 기존 설계의 나사 물림 깊이를 유지했습니다.

**슬라이싱 시험 조건**은 0.4 mm 노즐, 0.20 mm 층 높이, 외벽 6줄, 외벽 선폭 0.45 mm, cubic 채움 50%, 상·하면 각 6층, 브림 8 mm, 서포트 활성입니다. PrusaSlicer 2.7.2에서 이 설정으로 최상단 82 mm까지 슬라이싱했습니다. FDM_R6.ini에는 이 조형 조건이 들어 있습니다. 노즐·베드 온도와 냉각은 사용하는 필라멘트 및 프린터 프로필에서 설정하세요. 타이 구멍과 와셔 받침의 서포트를 제거한 뒤 나사와 와셔가 끝까지 들어가는지 먼저 확인합니다.

**같은 하중에서의 밑판 비교**에는 장착물 100 g, 등가 3 g, 같은 방향 케이블 하중 5 N, 모멘트암 40 mm를 가정했습니다. 폭 29 mm인 직사각형 단면의 명목 굽힘응력은 R5 4.11 MPa, R6 1.83 MPa입니다. 완전 충전 PLA 밀도 1.24 g/cm³를 가정한 브라켓 단독 질량은 24.3 g입니다. 실제 출력 질량은 채움과 외벽 설정에 따라 달라집니다.

**형상별 강성 해석**에서는 재료를 탄성계수 2 GPa, 포아송비 0.35인 균질 고체로 두고 두 모터 나사 주변 발 하단을 고정했습니다. 카메라 패드에 총 2.943 N, 한쪽 타이 고리에 5 N을 로봇 손목의 +X 방향으로 가했습니다. 사면체 최대 부피 2 mm³ 조건에서 카메라 패드의 하중 방향 평균 변위는 R5 3.95 mm, R6 0.20 mm이고 타이 고리에서는 각각 5.72 mm와 0.36 mm였습니다. 이는 형상을 비교하기 위한 선형 탄성 계산입니다. 실제 벽·채움 패턴, 층간 접착, 나사 풀림 및 파손 하중은 모델에 포함되지 않습니다. 두 가지 메시 해상도의 원자료는 FE_comparison.txt에 있습니다.

**출력물 검수**는 카메라를 달기 전에 실제 출력물과 사용할 나사·와셔를 고정 지그에 조립해 진행합니다. 약 100 g의 더미를 카메라 위치에 고정하고, 타이로 고정한 케이블에 스프링 저울로 5 N까지 서서히 힘을 가해 손을 떼기 전후의 기울기와 잔류 변형을 비교합니다. 보강대 뿌리·나사 받침·타이 구멍의 층 갈라짐이나 와셔 눌림도 확인하세요. 이 시험은 반복 운전 수명과 재료별 파단 하중을 측정하지 않습니다.

## 충돌 검사

프로젝트 3 카메라 장착형에서 joint2 상한은 1.12 rad, joint3 상한은 0.25 rad, joint4 범위는 −1.30~0.35 rad입니다. URDF와 ros2_control에 같은 값을 적용했습니다. 기본 로봇은 원래 관절 한계를 사용합니다. 프로젝트 3용 MoveIt 실행 옵션은 project3_cameras:=true입니다.

- R4에서 장착물과 차체·link1~3의 접촉이 검출된 109개 표본은 모두 새 범위 밖입니다. R6의 625개 격자 표본과 8,000개 난수 표본에서 해당 접촉은 0건이었습니다. 격자 밖 임의 경로에는 별도 충돌 검사가 필요합니다.
- 허용 범위에서 손가락과 카메라 장착물의 간격 하한은 22.31 mm, 손목 회전 중 장착물과 link4 사이의 하한은 5.45 mm입니다. 직경 6 mm 공구의 여유는 모터 나사 0.68 mm, 카메라 나사 1.78 mm입니다.

## 캔·병·종이팩 파지와 복귀

차체를 정지시키고 base_footprint 기준 (−80, 300) mm에 빈 물품을 세웠습니다. 각 회차는 준비 자세에서 시작해 물품 위 55 mm까지 접근하고, 파지 높이로 내려가 손가락을 닫은 뒤 50 mm 들어 올립니다. 이후 물품을 잡은 채 같은 준비 위치(−80, 295, 215 mm)로 돌아와 1초간 유지합니다.

| 물품 | 파지 높이 | 손목 하향각 | 복귀·유지 중 물품 최저점과 바닥 사이의 최소 거리 | 종료 시 기울기 |
|---|---:|---:|---:|---:|
| 빈 캔 11 g | 65 mm | 0.45 rad | 49.6 mm | 0.2° |
| 빈 페트병 15 g | 160 mm | 0.45 rad | 24.9 mm | 0.9° |
| 빈 종이팩 10 g | 76 mm | 0.22 rad | 39.6 mm | 16.1° |

MuJoCo에서 손가락 메시를 다섯 구간씩 볼록 형상으로 근사했습니다. 수업용 물품의 충돌 형상과 질량을 사용했습니다. 손목은 두 축으로 이동하는 장치로 구동하고 양쪽 손가락은 각각 최대 1 N으로 닫습니다. 물품은 자유 강체이며 손에 붙이는 제약은 없습니다. 복귀·유지의 매 스텝에서 양쪽 접촉, 바닥 접촉 해제, 마지막 1초 동안 종료 위치로부터 3 mm 이내임을 확인했습니다. 전체 관절 모터의 토크와 실물 마찰력은 검증 대상에 포함하지 않았습니다.

2 ms마다 손목 위치로부터 네 관절의 역기구학 해를 계산하고, 같은 시각의 손가락 위치와 물품 자세를 최종 URDF에 대입했습니다. 세 경로에서 차체 본체·바퀴·Pi 카메라·팔·손목 조립체·물품·바닥 사이의 예기치 않은 메시 접촉과 팔 관절 한계 초과를 검사했습니다. 설계상 붙어 있는 링크, 그리퍼 가이드, 물품과 바닥의 초기 접촉, 집은 물품과 손가락 접촉은 허용합니다. 케이블 자유 구간, 미로 벽, 수거함은 이 정차 파지 시험에 포함하지 않았습니다. 이 모델의 회차별 좌표값은 실물 로봇에 바로 전송할 명령이 아닙니다.

## 파일과 재현 방법

ZIP의 project3.urdf는 같은 디렉터리의 meshes를 읽습니다. project3_arm.glb는 팔 단독 조립 모델이고, D435_R6_FDM_mm.stl은 출력용입니다. overlay에는 지정 저장소에서 R6 옵션을 재생성하는 소스가 들어 있습니다. CSV의 item_x, item_y, item_z(m)는 차체 옆을 향한 시험 좌표계이며 물품 바닥 중심에 고정된 원점의 위치입니다. 관절각은 rad입니다.

ZIP을 푼 위치에서 아래 명령을 실행합니다. 접촉 시뮬레이션에 사용한 MuJoCo 버전은 4.0.1입니다.

```bash
python3 -m pip install 'mujoco==4.0.1' trimesh scipy numpy shapely python-fcl
mkdir -p replay
python3 check_assembly.py project3.urdf replay
python3 grasp_trials.py meshes/open_manipulator_x replay
python3 path_collision.py project3.urdf replay
```
