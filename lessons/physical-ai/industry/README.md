# 산업 현장 8곳과 작업 물체 32종

현장별로 정면, 측면, 조도 저하, 가림을 비교합니다. 모두 수업용으로 만든 **정적 3D 모형**입니다. 작업 부품은 각 파일의 `/World/Part_01`부터 `Part_04`까지입니다. x축을 따라 왼쪽부터 배치했습니다. 단위는 m이고 기본 중심 간격은 0.32 m입니다.

[산업 현장 8곳과 장면 32개 비교 PDF](gallery.pdf) · [코드 실습 시작하기](../README.md) · [장면 생성기](../factory.py)

[Waffle 집기·운반 실습](../isaac/README.md)에서는 아래 공정과 물체 번호를 선택해 동적 하중을 만듭니다. 예를 들어 음료 충전의 세 번째 물체는 `--site dairy --part 3`입니다. 아래 정적 USDA 파일은 장면 비교용입니다.

## 택배 분류

소형 택배 · 완충 봉투 · 보냉 상자 · 합포장 상자

![택배 분류 정면](parcel_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](parcel_base.jpg) | [장면](parcel_base.usda) |
| 측면 | [그림](parcel_side.jpg) | [장면](parcel_side.usda) |
| 조도 저하 | [그림](parcel_dim.jpg) | [장면](parcel_dim.usda) |
| 가림 | [그림](parcel_occlusion.jpg) | [장면](parcel_occlusion.usda) |

`python3 factory.py parcel --view side --spacing 0.36`

## 기계 가공

단차 축 · 플랜지 · 풀리 · 금속 블록

![기계 가공 정면](machine_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](machine_base.jpg) | [장면](machine_base.usda) |
| 측면 | [그림](machine_side.jpg) | [장면](machine_side.usda) |
| 조도 저하 | [그림](machine_dim.jpg) | [장면](machine_dim.usda) |
| 가림 | [그림](machine_occlusion.jpg) | [장면](machine_occlusion.usda) |

`python3 factory.py machine --view side --spacing 0.36`

## 전자 조립

제어 기판 · 릴레이 모듈 · 센서 보드 · 전원 모듈

![전자 조립 정면](smt_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](smt_base.jpg) | [장면](smt_base.usda) |
| 측면 | [그림](smt_side.jpg) | [장면](smt_side.usda) |
| 조도 저하 | [그림](smt_dim.jpg) | [장면](smt_dim.usda) |
| 가림 | [그림](smt_occlusion.jpg) | [장면](smt_occlusion.usda) |

`python3 factory.py smt --view side --spacing 0.36`

## 음료 충전

우유병 · 주스병 · 알루미늄 캔 · 종이팩

![음료 충전 정면](dairy_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](dairy_base.jpg) | [장면](dairy_base.usda) |
| 측면 | [그림](dairy_side.jpg) | [장면](dairy_side.usda) |
| 조도 저하 | [그림](dairy_dim.jpg) | [장면](dairy_dim.usda) |
| 가림 | [그림](dairy_occlusion.jpg) | [장면](dairy_occlusion.usda) |

`python3 factory.py dairy --view side --spacing 0.36`

## 의약품 포장

갈색 시약병 · 블리스터 팩 · 바이알 · 약품 상자

![의약품 포장 정면](pharma_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](pharma_base.jpg) | [장면](pharma_base.usda) |
| 측면 | [그림](pharma_side.jpg) | [장면](pharma_side.usda) |
| 조도 저하 | [그림](pharma_dim.jpg) | [장면](pharma_dim.usda) |
| 가림 | [그림](pharma_occlusion.jpg) | [장면](pharma_occlusion.usda) |

`python3 factory.py pharma --view side --spacing 0.36`

## 자동차 부품

휠 허브 · 스프링 · 오일 필터 · 브레이크 디스크

![자동차 부품 정면](auto_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](auto_base.jpg) | [장면](auto_base.usda) |
| 측면 | [그림](auto_side.jpg) | [장면](auto_side.usda) |
| 조도 저하 | [그림](auto_dim.jpg) | [장면](auto_dim.usda) |
| 가림 | [그림](auto_occlusion.jpg) | [장면](auto_occlusion.usda) |

`python3 factory.py auto --view side --spacing 0.36`

## 배터리 조립

원통형 셀 · 각형 셀 · 파우치 셀 · 버스바

![배터리 조립 정면](battery_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](battery_base.jpg) | [장면](battery_base.usda) |
| 측면 | [그림](battery_side.jpg) | [장면](battery_side.usda) |
| 조도 저하 | [그림](battery_dim.jpg) | [장면](battery_dim.usda) |
| 가림 | [그림](battery_occlusion.jpg) | [장면](battery_occlusion.usda) |

`python3 factory.py battery --view side --spacing 0.36`

## 재활용 선별

세제 용기 · 음료 캔 · 폐지 묶음 · 플라스틱 병

![재활용 선별 정면](recycle_base.jpg)

| 조건 | 미리보기 | OpenUSD |
|---|---|---|
| 정면 | [그림](recycle_base.jpg) | [장면](recycle_base.usda) |
| 측면 | [그림](recycle_side.jpg) | [장면](recycle_side.usda) |
| 조도 저하 | [그림](recycle_dim.jpg) | [장면](recycle_dim.usda) |
| 가림 | [그림](recycle_occlusion.jpg) | [장면](recycle_occlusion.usda) |

`python3 factory.py recycle --view side --spacing 0.36`

## 장면을 직접 바꾸려면

- `lessons/physical-ai`에서 위 명령을 실행합니다. --spacing은 0.30~0.40 m입니다. --view는 base, side, dim, occlusion 중 고릅니다. 같은 이름의 실험 장면은 새로 실행할 때 갱신됩니다.
- `factory.py`의 layout 함수에서 물체의 색이나 크기 하나를 바꾸고 다른 간격으로 내보내세요. 조명이 바뀌면 물체의 실제 치수도 달라질지 예측하고 비교하세요.
- Isaac Sim의 File 메뉴에서 생성한 USDA를 연 다음 /World/StudyCamera를 선택합니다. 부품은 고정된 충돌 도형입니다. 센서, 움직이는 벨트, 관절, 물체 집기 제어는 포함하지 않습니다.
- 미리보기는 같은 기하 배치와 카메라를 Mitsuba에서 렌더링한 자료입니다. 조명과 재질은 뷰어에 따라 달라집니다. 미리보기는 자동으로 갱신되지 않습니다.
