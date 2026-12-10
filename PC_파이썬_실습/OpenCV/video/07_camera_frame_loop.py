
"""
예제 07: 카메라에서 프레임 반복 취득하기

학습 목표
1. 동영상이 연속된 프레임으로 구성된다는 것을 이해한다.
2. 반복문으로 카메라에서 프레임을 읽는다.
3. 일정한 간격으로 프레임을 JPG 파일에 저장한다.

핵심 함수
- cap.read() : 새로운 프레임 취득

이번 예제에서는 1초 간격으로
5장의 이미지를 저장한다.
"""

import cv2
import os
import time
from pathlib import Path

# -----------------------------------------
# 1. 기본 설정
# -----------------------------------------

CAMERA_INDEX = 0

# 저장할 이미지 개수
FRAME_COUNT = 5

# 이미지 저장 간격 (초)
INTERVAL = 1

# Python 파일이 있는 폴더를 작업 폴더로 사용
BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)

# -----------------------------------------
# 2. 카메라 연결
# -----------------------------------------

cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

if not cap.isOpened():
    cap.release()
    cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    raise RuntimeError("카메라 연결 실패!")

print("카메라 연결 성공!")

try:
    # 카메라 준비 시간
    time.sleep(1)

    print("프레임 수집 시작")

    # -----------------------------------------
    # 3. 프레임 반복 취득
    # -----------------------------------------

    # range(1, 6)은 1부터 5까지 반복
    for number in range(1, FRAME_COUNT + 1):

        # 카메라에서 현재 프레임 한 장 읽기
        ret, frame = cap.read()

        # 읽기에 실패하면 반복 종료
        if not ret:
            print("프레임 읽기 실패!")
            break

        # 각 프레임을 다른 이름으로 저장
        # :02d는 정수를 두 자리로 표시한다.
        # 예: 01, 02, 03, 04, 05
        filename = f"07_frame_{number:02d}.jpg"

        # JPG 파일로 저장
        success = cv2.imwrite(filename, frame)

        if not success:
            raise RuntimeError(f"이미지 저장 실패: {filename}")

        print(f"{number}번째 프레임 저장: {filename}")

        # 마지막 프레임을 저장한 뒤에는 대기 불필요
        if number < FRAME_COUNT:
            time.sleep(INTERVAL)

    print("프레임 수집 종료")

finally:
    # 카메라 연결 해제
    cap.release()

print("프로그램 종료")
