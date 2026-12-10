"""예제 04: while 반복문으로 영상의 프레임 연속 읽기

이번 예제의 핵심: cap.read() 반복 호출
동영상은 '프레임 읽기 -> 처리 -> 다음 프레임'을 반복합니다.
"""
from pathlib import Path
import cv2

BASE_DIR = Path(__file__).resolve().parent
VIDEO_FILE = BASE_DIR / "sample_video.avi"
cap = cv2.VideoCapture(str(VIDEO_FILE))

try:
    if not cap.isOpened():
        raise FileNotFoundError(f"영상을 열 수 없습니다: {VIDEO_FILE}")

    count = 0
    while True:
        # read()를 다시 호출할 때마다 다음 프레임으로 이동합니다.
        ok, frame = cap.read()
        if not ok:
            # 영상 끝에 도달하면 보통 ok=False가 됩니다.
            break
        count += 1

        # 매 30번째 프레임만 JPG로 저장합니다.
        # 모든 프레임을 저장하면 파일이 지나치게 많아질 수 있습니다.
        if count % 30 == 0:
            output = BASE_DIR / f"04_frame_{count:03d}.jpg"
            cv2.imwrite(str(output), frame)
            print(f"{count:3d}번째 프레임 저장: {output.name}")

    print(f"총 {count}개 프레임을 읽었습니다.")
finally:
    cap.release()
