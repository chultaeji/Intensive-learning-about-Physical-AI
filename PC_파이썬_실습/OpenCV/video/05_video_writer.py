"""예제 05: OpenCV로 새 동영상 파일 저장하기

이번 예제의 핵심: cv2.VideoWriter()
영상의 각 프레임을 차례대로 파일에 기록합니다.
"""
from pathlib import Path
import cv2

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "sample_video.avi"
OUTPUT_FILE = BASE_DIR / "05_saved_video.avi"
cap = cv2.VideoCapture(str(INPUT_FILE))
writer = None

try:
    if not cap.isOpened():
        raise FileNotFoundError(f"영상을 열 수 없습니다: {INPUT_FILE}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps <= 0 or width <= 0 or height <= 0:
        raise RuntimeError("영상의 FPS 또는 해상도를 읽지 못했습니다.")

    # FourCC: 저장할 동영상 압축 방식(코덱)을 가리키는 4글자 코드
    # MJPG와 AVI는 교육용으로 비교적 간단한 조합입니다.
    codec = cv2.VideoWriter_fourcc(*"MJPG")

    # 핵심 함수: VideoWriter(출력 경로, 코덱, FPS, (가로, 세로))
    # 출력 프레임 크기는 width x height와 정확히 같아야 합니다.
    writer = cv2.VideoWriter(str(OUTPUT_FILE), codec, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError("영상 저장기를 열 수 없습니다. 코덱 설치를 확인하세요.")

    count = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        writer.write(frame)  # 현재 프레임 한 장을 새 동영상에 기록
        count += 1

    print(f"{count}개 프레임 저장 완료: {OUTPUT_FILE.name}")
finally:
    cap.release()
    if writer is not None:
        writer.release()  # 저장을 끝내고 영상 파일을 정상적으로 마무리
