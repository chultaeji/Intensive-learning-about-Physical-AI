"""예제 02: 동영상의 속성(FPS, 해상도, 프레임 수) 확인

이번 예제의 핵심: cap.get()
동영상의 FPS는 1초 동안 재생할 프레임 수를 의미합니다.
"""
from pathlib import Path
import cv2

VIDEO_FILE = Path(__file__).resolve().parent / "sample_video.avi"
cap = cv2.VideoCapture(str(VIDEO_FILE))

try:
    if not cap.isOpened():
        raise FileNotFoundError(f"영상을 열 수 없습니다: {VIDEO_FILE}")

    # 핵심 함수: cap.get(속성 이름)
    # CAP_PROP_FPS: 기록된 영상의 초당 프레임 수
    # CAP_PROP_FRAME_WIDTH/HEIGHT: 한 프레임의 가로/세로 픽셀 수
    # CAP_PROP_FRAME_COUNT: 영상에 포함된 총 프레임 수
    
    #fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"FPS          : {fps:.1f}")
    print(f"영상 해상도  : {width} x {height} 픽셀")
    print(f"전체 프레임  : {frame_count}개")

    # 영상 길이의 대략적인 값 = 프레임 수 / FPS
    # 일부 파일은 메타데이터가 부정확할 수 있습니다.
    if fps > 0:
        print(f"영상 길이    : 약 {frame_count / fps:.2f}초")
finally:
    cap.release()
