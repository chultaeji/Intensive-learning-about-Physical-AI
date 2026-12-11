# Intensive Learning-Physical-AI
몰입심화학습 수업으로 physical ai에 대해서 공부한 것을 정리한 레포입니다!

## 팀 프로젝트: A/B/C 멀티 보드 Physical AI 통합 모니터링
설비가 이상할 때 옆에 사람이 있는지 함께 확인하는 시스템입니다.

![관제 화면](발표자료/img/monitor.png)

| 장치 | 역할 |
|---|---|
| A 보드 | 진동으로 설비 상태를 분류하고 온습도를 측정 |
| B 보드 | 정면 카메라로 사람을 찾아 인원수 계산 |
| C 보드 | 측면 카메라로 B가 못 보는 곳을 보완 |
| PC | 상태와 인원수(MQTT), 카메라 영상(HTTP)을 한 화면에 표시 |

시연에서 B 보드가 놓친 두 사람을 C 보드가 찾았습니다.

- [발표자료 PDF](발표자료/A-B-C_통합모니터링_발표자료.pdf)
- [시연 영상](발표자료/media/demo.mp4)

팀원: 김나연, 이영호(컴퓨터공학과), 김우연(기계공학과)

## 결과
네 가지 움직임(정지, 미세 진동, 직선 왕복, 원 운동)을 Random Forest로 분류했습니다. 5-Fold 교차검증 결과이며, 수업에서 받은 데이터가 포함돼 있습니다.

| 분석 구간 | 정확도 |
|---|---|
| 4초 | 99.2% (120개 중 119개) |
| 2초 | 97.9% (240개 중 235개) |

더 빨리 판단하려고 2초 모델을 썼습니다.

## 실행 방법
코드는 `6-7회차_팀프로젝트` 폴더에 있습니다.

| 장치 | 폴더 | 실행 명령 | MQTT 토픽 |
|---|---|---|---|
| A 보드 | `A_RPi` | `python3 realtime_mqtt.py` | `physicalai/team03/a/telemetry` |
| B 보드 | `B_RPi` | `python3 person_stream_mqtt.py b` | `physicalai/team03/wy/telemetry` |
| C 보드 | `B_RPi` | `python3 person_stream_mqtt.py c` | `physicalai/team03/ho/telemetry` |
| PC | `PC_team03_monitor` | `py pc_monitor_07.py` | 위 세 토픽을 모두 수신 |

실행하기 전에 두 보드 코드와 PC의 `config.py`에서 아래 값을 환경에 맞게 바꿔야 합니다.
- `MQTT_USERNAME`, `MQTT_PASSWORD`: 저장소에는 비워 두었습니다.
- `BROKER_HOST`: MQTT 브로커 주소
- `B_BOARD_IP`, `C_BOARD_IP`: 카메라 보드 주소 (`config.py`에만 있음)

## 폴더
| 폴더 | 내용 |
|---|---|
| `2회차_센서와_카메라` | GPIO, 온습도, 가속도, 카메라 |
| `3회차_데이터_수집` | 10Hz와 50Hz 움직임 데이터 |
| `4회차_동작_분류` | 동작 3종 분류, Decision Tree와 Random Forest 비교 |
| `5회차_비전_AI` | YuNet 얼굴 검출과 LED 경보 |
| `6-7회차_팀프로젝트` | A 보드, B·C 보드(공통 코드), MQTT 연습, PC 관제 화면 |
| `PC_파이썬_실습` | Pandas, OpenCV, PC 모니터링 단계별 실습 |
| `발표자료` | HTML, PDF, PPT, 시연 영상 |

## 참고
- 수업 실습 코드를 바탕으로 작성했습니다.
- 팀 프로젝트 코드는 MQTT 계정을 지우고 올렸습니다. 계정이 적힌 나머지 실습 파일은 올리지 않아, `PC_파이썬_실습`의 일부 코드는 이 저장소만으로 실행되지 않습니다.
- 경보음과 설비 정지는 설계안이며 아직 구현하지 않았습니다.
