"""
예제 06: Windows 카메라에서 프레임 한 장 취득하기

학습 목표
1. OpenCV로 카메라를 연결하는 방법을 이해한다.
2. 카메라에서 이미지 한 장을 읽는다.
3. 취득한 이미지를 JPG 파일로 저장한다.

핵심 함수
- cv2.VideoCapture() : 카메라 연결
- cap.read()         : 카메라에서 프레임 읽기

실행 환경
- Windows 데스크톱 + USB 웹캠
- Windows 노트북 + 내장 카메라
"""

import cv2
import os
import time
from pathlib import Path

# -----------------------------------------
# 1. 카메라 설정
# -----------------------------------------

# Windows가 카메라에 부여한 번호
# 일반적으로 0번이 기본 카메라이다.
# 연결되지 않으면 1번 또는 2번을 시도한다.
CAMERA_INDEX = 0

# 결과 파일을 Python 소스와 같은 폴더에 저장
BASE_DIR = Path(__file__).resolve().parent

# 현재 작업 폴더를 Python 파일이 있는 폴더로 변경
# OpenCV에 전달하는 파일명에 한글 경로가
# 포함되지 않도록 하기 위한 처리
os.chdir(BASE_DIR)

OUTPUT_FILE = "06_camera_frame.jpg"

# -----------------------------------------
# 2. 카메라 연결
# -----------------------------------------

# Windows의 DirectShow 방식으로 카메라 연결
cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

# DirectShow에서 연결되지 않으면
# OpenCV 기본 방식으로 다시 시도
if not cap.isOpened():
    cap.release()
    cap = cv2.VideoCapture(CAMERA_INDEX)

# 카메라 연결 여부 확인
if not cap.isOpened():
    raise RuntimeError(
        "카메라 연결 실패! 카메라 번호와 연결 상태를 확인하세요."
    )

print("카메라 연결 성공!")

try:
    # 카메라가 준비될 시간을 잠시 확보
    time.sleep(1)

    # -----------------------------------------
    # 3. 이미지 한 장 취득
    # -----------------------------------------

    # read()는 두 개의 값을 반환한다.
    # ret   : 프레임 읽기 성공 여부 (True/False)
    # frame : 취득한 이미지 데이터
    ret, frame = cap.read()

    # 이미지 취득 실패 확인
    if not ret:
        raise RuntimeError("카메라에서 이미지를 읽지 못했습니다.")

    # 이미지의 크기 확인
    # shape = (높이, 너비, 채널 수)
    height, width, channels = frame.shape

    print(f"이미지 너비: {width}px")
    print(f"이미지 높이: {height}px")
    print(f"채널 수: {channels}")

    # -----------------------------------------
    # 4. 이미지 저장
    # -----------------------------------------

    # 취득한 이미지를 JPG 파일로 저장
    success = cv2.imwrite(OUTPUT_FILE, frame)

    if not success:
        raise RuntimeError("이미지 저장 실패!")

    print(f"이미지 저장 완료: {OUTPUT_FILE}")

finally:
    # 카메라를 사용한 뒤 반드시 해제한다.
    # 다른 프로그램에서도 사용할 수 있도록 하기 위함
    cap.release()

print("프로그램 종료")
