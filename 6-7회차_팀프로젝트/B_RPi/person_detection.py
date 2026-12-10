# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] 카메라 화면에서 사람만 찾아 위치와 인원수를 구한다. (B·C 공통)
# ======================================================================

"""경희대학교 Physical AI 6회차 - 사람 검출 AI.

Raspberry Pi B:
    Camera Module 3 -> MobileNet-SSD -> 사람 검출
    -> 검출 인원수 출력

실행:
    python3 person_detection.py

화면 없는 SSH 환경:
    python3 person_detection.py --headless

종료:
    영상 창에서 q 또는 터미널에서 Ctrl+C

MQTT 발행 기능은 다음 단계에서 추가합니다.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
import numpy as np
from picamera2 import Picamera2


ROOT = Path(__file__).resolve().parent

MODEL_DIR = ROOT / "models"
PROTOTXT = MODEL_DIR / "deploy.prototxt"
MODEL = MODEL_DIR / "mobilenet_iter_73000.caffemodel"

# MobileNet-SSD에서 person 클래스 번호
# [설계 의도] 얼굴이 아니라 사람 전체를 찾는 모델을 썼다.
# 작업자가 카메라를 보고 있지 않아도 검출해야 하기 때문이다.
PERSON_CLASS_ID = 15

# 검출 신뢰도 기준
# 기준을 낮추면 물건을 사람으로 잘못 보고, 높이면 일부만 보이는 사람을 놓친다.
# 시연에서도 머리 윗부분만 보일 때 놓친 장면이 있어 카메라 수를 늘려 보완했다.
CONFIDENCE_THRESHOLD = 0.50

# 카메라 영상 크기
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# 인원수 출력 간격
PRINT_INTERVAL = 1.0


def load_model():
    """사전 학습된 MobileNet-SSD 모델을 읽습니다."""

    if not PROTOTXT.is_file():
        raise FileNotFoundError(
            f"모델 설정 파일이 없습니다: {PROTOTXT}"
        )

    if not MODEL.is_file():
        raise FileNotFoundError(
            f"모델 가중치 파일이 없습니다: {MODEL}"
        )

    net = cv2.dnn.readNetFromCaffe(
        str(PROTOTXT),
        str(MODEL),
    )

    net.setPreferableBackend(
        cv2.dnn.DNN_BACKEND_OPENCV
    )
    net.setPreferableTarget(
        cv2.dnn.DNN_TARGET_CPU
    )

    return net


# 검출만 담당하는 함수로 나눠, 영상 전송 프로그램에서도 그대로 다시 쓴다.
def detect_people(net, frame):
    """영상에서 사람을 검출합니다.

    반환:
        사람의 위치 및 신뢰도 목록
    """

    height, width = frame.shape[:2]

    # MobileNet-SSD 입력 형태로 변환
    blob = cv2.dnn.blobFromImage(
        frame,
        scalefactor=1.0 / 127.5,
        size=(300, 300),
        mean=(127.5, 127.5, 127.5),
        swapRB=False,
        crop=False,
    )

    net.setInput(blob)

    # AI 추론
    detections = net.forward()

    people = []

    for i in range(detections.shape[2]):
        confidence = float(
            detections[0, 0, i, 2]
        )

        class_id = int(
            detections[0, 0, i, 1]
        )

        # person 클래스만 사용
        if class_id != PERSON_CLASS_ID:
            continue

        if confidence < CONFIDENCE_THRESHOLD:
            continue

        # 검출 좌표를 원본 영상 크기로 변환
        box = detections[0, 0, i, 3:7] * np.array(
            [width, height, width, height]
        )

        x1, y1, x2, y2 = box.astype(int)

        # 영상 범위에 맞게 좌표 제한
        x1 = max(0, min(x1, width - 1))
        y1 = max(0, min(y1, height - 1))
        x2 = max(0, min(x2, width - 1))
        y2 = max(0, min(y2, height - 1))

        if x2 <= x1 or y2 <= y1:
            continue

        people.append({
            "box": (x1, y1, x2, y2),
            "confidence": confidence,
        })

    return people


def draw_results(frame, people):
    """검출된 사람의 위치와 인원수를 표시합니다."""

    for person in people:
        x1, y1, x2, y2 = person["box"]
        confidence = person["confidence"]

        # 사람 위치에 사각형 표시
        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2,
        )

        label = f"Person {confidence:.2f}"

        cv2.putText(
            frame,
            label,
            (x1, max(20, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
        )

    # 화면 상단에 총 검출 인원수 표시
    count = len(people)

    cv2.putText(
        frame,
        f"People: {count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0, 255, 255),
        2,
    )

    return frame


def main():
    parser = argparse.ArgumentParser(
        description="Raspberry Pi 사람 검출 AI"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="영상 창을 표시하지 않습니다.",
    )

    args = parser.parse_args()

    print("=" * 50)
    print("Physical AI 6회차 - Raspberry Pi B")
    print("MobileNet-SSD 사람 검출")
    print("=" * 50)

    # 1. AI 모델 불러오기
    print("\n[1] AI 모델 로딩")
    net = load_model()
    print("모델 로딩 완료")

    # 2. 카메라 초기화
    print("\n[2] 카메라 초기화")

    camera = Picamera2()

    config = camera.create_video_configuration(
        main={
            "size": (FRAME_WIDTH, FRAME_HEIGHT),
            "format": "RGB888",
        }
    )

    camera.configure(config)

    try:
        camera.start()
        print("카메라 시작 완료")

        # 카메라 자동 노출 안정화 시간
        time.sleep(1.0)

        last_print = time.monotonic()

        print("\n[3] 사람 검출 시작")
        print("종료: q 또는 Ctrl+C\n")

        while True:
            # 카메라 프레임 가져오기
            frame = camera.capture_array("main")

            # 사람 검출 AI 실행
            people = detect_people(net, frame)

            # 검출된 인원수
            count = len(people)

            # 향후 MQTT로 전송할 핵심 정보
            person_detected = count > 0

            # 1초마다 터미널 출력
            now = time.monotonic()

            if now - last_print >= PRINT_INTERVAL:
                print(
                    f"검출 인원: {count}명 "
                    f"| 사람 검출: {person_detected}"
                )
                last_print = now

            if not args.headless:
                # 검출 결과를 원본 영상에 표시
                display = draw_results(
                    frame.copy(),
                    people,
                )

                cv2.imshow(
                    "Physical AI - Person Detection",
                    display,
                )

                # q 키로 종료
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")

    finally:
        camera.stop()
        camera.close()

        if not args.headless:
            cv2.destroyAllWindows()

        print("카메라 연결 종료")

if __name__ == "__main__":
    main()
