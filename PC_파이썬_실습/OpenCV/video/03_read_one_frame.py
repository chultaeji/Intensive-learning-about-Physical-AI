"""예제 03: 동영상에서 사진(프레임) 한 장 꺼내기

이번 예제의 핵심: cap.read()
OpenCV에서 동영상 프레임은 이미지와 같은 NumPy 배열입니다.
"""
#03_read_one_frame.py

from pathlib import Path
import cv2

BASE_DIR = Path(__file__).resolve().parent
VIDEO_FILE = BASE_DIR / "sample_video.avi"
OUTPUT_FILE = BASE_DIR / "03_first_frame.jpg"
cap = cv2.VideoCapture(str(VIDEO_FILE))

try:
    if not cap.isOpened():
        raise FileNotFoundError(f"영상을 열 수 없습니다: {VIDEO_FILE}")

    # 핵심 함수: cap.read() -> (성공 여부, 이미지 배열)
    # ok가 True이면 frame에 영상의 첫 번째 이미지가 들어 있습니다.
    ok, frame = cap.read()
    if not ok:
        raise RuntimeError("첫 번째 프레임을 읽지 못했습니다.")

    # frame.shape: (높이, 너비, 채널 수)
    print(f"첫 번째 프레임 크기: {frame.shape}")

    # 5회차 정지 이미지 예제에서 배운 imwrite() 재사용
    # SSH 터미널에서는 창 대신 JPG 파일로 결과를 확인합니다.
    saved = cv2.imwrite(str(OUTPUT_FILE), frame)
    if not saved:
        raise RuntimeError("JPG 저장 실패")
    print(f"저장 완료: {OUTPUT_FILE.name}")
finally:
    cap.release()
