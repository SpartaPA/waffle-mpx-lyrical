# Isaac Sim 실행 기록

[학생 실습으로 돌아가기](../README.md)

2026년 12월 16일에 Linux, NVIDIA GeForce RTX 5060 Laptop GPU, Isaac Sim 6.1.0.0, Python 3.12 환경에서 측정했습니다. 한 번에 시뮬레이터 한 개를 실행했습니다. 표의 시간은 시뮬레이션 기준입니다. 각 행은 개별 시험 결과입니다.

| 실행 조건 | 집기 단계 최대 상승 | 들고 후진한 차체 거리 | 양쪽 동시 접촉 | 하차 중심 오차 | 결과 |
|---|---:|---:|---:|---:|---|
| [학생 시작 파일](starter/policy.py) · 상자, 집기까지만 | 0 mm | — | — | — | [집기 실패](starter/result.json) |
| 기준 주행 · 상자 8 g, 0.52 m | 58.68 mm | 495.60 mm | 11.25초 | 1.46 mm | [통과](parcel/result.json) · [영상](parcel/run.mp4) |
| 학생 파일 수정 · 상자 8 g, 0.52 m | 58.68 mm | 495.60 mm | 11.25초 | 1.46 mm | [통과](student/result.json) |
| 하차 시점만 앞당김 · 상자 8 g, 0.52 m | 58.68 mm | 495.60 mm | 11.25초 | 30.96 mm | [하차 실패](early/result.json) |
| 학생 파일 수정 · 원통형 캔 8 g, 0.52 m | 58.59 mm | 495.11 mm | 11.50초 | 1.50 mm | [통과](can/result.json) · [영상](can/run.mp4) |
| 학생 파일 수정 · 각형 셀 지그 12 g, 0.60 m, GUI | 58.57 mm | 570.95 mm | 13.25초 | 1.98 mm | [통과](battery/result.json) |

표의 상승량은 `trace.csv`에서 `phase=pick`인 동안의 최대 상승입니다. `result.json`의 `peak_lift_mm`는 전체 미션 중 최고점으로, 하차 위치로 정렬하는 동안 더 높아질 수 있습니다. 각 성공 시험에서 완전히 놓은 뒤 2.23초 동안 물체가 안정적이었습니다.

## 같은 상자, 다른 하차 시점

[성공 기록](student/trace.csv)과 [실패 기록](early/trace.csv)에서 `opening=True`인 행의 물체 높이와 시각을 비교해 보세요.

## 기록 다시 채점하기

`lessons/physical-ai`에서 실행합니다. 저장된 여섯 회차를 다시 계산합니다. 새 주행을 시작하려면 [실습 방법](../README.md)을 따라 본인의 제어 코드를 실행하세요.

```bash
python3 isaac/replay.py isaac/evidence/{starter,parcel,student,early,can,battery}
```

[32종 구성 확인 기록](scenes.txt)은 `~/isaacsim6_venv/bin/python isaac/check_scenes.py`로 재현할 수 있습니다. 로봇 관절, 두 손가락 패드, 각 물체의 동적 강체와 충돌체를 검사합니다. 전체 운반 동작은 위 표에 있는 세 가지 물체로 검증했습니다. 다른 질량, 마찰, 로봇 모델을 쓰면 결과가 달라질 수 있습니다.
