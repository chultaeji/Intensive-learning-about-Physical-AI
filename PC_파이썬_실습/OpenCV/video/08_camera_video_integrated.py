
"""
예제 08: OpenCV 실시간 영상 처리 통합 실습

학습 목표
1. 카메라에서 프레임을 연속으로 취득한다.
2. 프레임의 해상도를 변경한다.
3. 이미지에 사각형과 문자를 표시한다.
4. 처리한 프레임을 동영상으로 저장한다.

활용 함수
- cv2.VideoCapture()
- cap.read()
- cv2.resize()
- cv2.rectangle()
- cv2.putText()
- cv2.VideoWriter()

주의
- 사각형 좌표는 사람이 직접 지정한다.
- AI가 객체를 검출하는 프로그램은 아니다.
"""

import cv2
import os
import time
from pathlib import Path

# -----------------------------------------
# 1. 기본 설정
# -----------------------------------------

CAMERA_INDEX = 0

# 저장할 영상의 해상도
# OpenCV는 (너비, 높이) 순서로 지정
WIDTH = 640
HEIGHT = 480
SIZE = (WIDTH, HEIGHT)

# 목표 저장 프레임 속도
FPS = 20

# 목표 영상 길이 (초)
DURATION = 8

# 저장할 전체 프레임 수
FRAME_COUNT = FPS * DURATION

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)

OUTPUT_VIDEO = "08_camera_processed.avi"
OUTPUT_IMAGE = "08_last_frame.jpg"

# -----------------------------------------
# 2. 카메라 연결
# -----------------------------------------

cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

if not cap.isOpened():
    cap.release()
    cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    raise RuntimeError("카메라 연결 실패!")

# 동영상 저장 객체
writer = None

try:
    # 카메라 준비 시간
    time.sleep(2)

    # -----------------------------------------
    # 3. 동영상 저장 설정
    # -----------------------------------------

    # MJPG 방식으로 프레임을 압축하여 저장
    # 출력 파일 확장자는 .avi 사용
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")

    # 동영상 저장 객체 생성
    writer = cv2.VideoWriter(
        OUTPUT_VIDEO,
        fourcc,
        FPS,
        SIZE
    )

    if not writer.isOpened():
        raise RuntimeError("동영상 저장 객체 생성 실패!")

    print("영상 처리 시작")

    # 처리 시작 시각
    start_time = time.perf_counter()

    last_frame = None
    saved_count = 0

    # -----------------------------------------
    # 4. 프레임 취득 및 처리
    # -----------------------------------------

    for index in range(FRAME_COUNT):

        # 목표 시간에 맞춰 프레임 취득
        target_time = start_time + index / FPS

        delay = target_time - time.perf_counter()

        if delay > 0:
            time.sleep(delay)

        # ① 카메라에서 프레임 한 장 취득
        ret, frame = cap.read()

        if not ret:
            print("프레임 읽기 실패!")
            break

        # ② 프레임 크기를 320 x 240으로 변경
        small = cv2.resize(frame, SIZE)

        # ③ 이미지에 사각형 그리기
        # (80, 40): 왼쪽 위 좌표
        # (240, 200): 오른쪽 아래 좌표
        # (0, 255, 0): 녹색 (BGR 순서)
        # 2: 선 두께
        cv2.rectangle(
            small,
            (80, 40),
            (240, 200),
            (0, 255, 0),
            2
        )

        # ④ 프레임 번호 표시
        # OpenCV 기본 글꼴은 한글을 지원하지 않음
        text = f"FRAME {index + 1}"

        cv2.putText(
            small,
            text,
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # ⑤ 처리한 프레임을 동영상에 저장
        writer.write(small)
        saved_count += 1

        # 마지막 프레임을 별도로 저장하기 위해 보관
        last_frame = small

        print(f"\r프레임 처리: {saved_count}/{FRAME_COUNT}",
              end="", flush=True)

    print()

    # -----------------------------------------
    # 5. 처리 결과 확인
    # -----------------------------------------

    # 마지막 처리 프레임을 JPG로 저장
    if last_frame is not None:
        if not cv2.imwrite(OUTPUT_IMAGE, last_frame):
            raise RuntimeError("마지막 프레임 저장 실패")

    elapsed = time.perf_counter() - start_time

    print(f"동영상 저장: {OUTPUT_VIDEO}")
    print(f"마지막 프레임: {OUTPUT_IMAGE}")

    print(f"저장된 프레임: {saved_count}개")

    # 파일에 설정한 FPS를 기준으로 계산한 재생 시간
    print(f"동영상 재생 길이: {saved_count / FPS:.1f}초")

    # 실제 촬영·처리에는 시간이 조금 더 걸릴 수 있음
    print(f"실제 처리 시간: {elapsed:.2f}초")

finally:
    # 동영상 파일 기록 마무리
    if writer is not None:
        writer.release()

    # 카메라 해제
    cap.release()

print("프로그램 종료")
