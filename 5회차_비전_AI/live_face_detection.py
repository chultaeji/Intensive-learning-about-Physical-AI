
# live_face_detection.py

import cv2
import time
from picamera2 import Picamera2

# 1. AI 모델 준비
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "", (320, 240), 0.5, 0.3, 5000
)

# 2. 카메라 설정
camera = Picamera2()
config = camera.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)
camera.configure(config)

frame_count = 0
last_status = ""

try:
    camera.start()
    time.sleep(2)
    start_time = time.perf_counter()

    print("실시간 얼굴 검출 시작 (종료: Ctrl+C)")

    while True:
        # 카메라 영상 취득
        frame = camera.capture_array()              # 프레임 가져오기
        small = cv2.resize(frame, (320, 240))       # 프레임 resize(크기 변경)

        # 얼굴 검출과 추론시간 측정
        t0 = time.perf_counter()
        _, faces = detector.detect(small)           # AI 추론
        inference_ms = (time.perf_counter() - t0) * 1000

        # 얼굴 검출 상태 판단
        if faces is None:
            face_count = 0
            status = "NO FACE"
        else:
            face_count = len(faces)
            status = "FACE"

        # 상태가 바뀔 때만 출력
        if status != last_status:
            print("상태 변경:", status)
            last_status = status

        # 1초마다 FPS 출력
        frame_count += 1
        elapsed = time.perf_counter() - start_time

        if elapsed >= 1:
            fps = frame_count / elapsed
            print(f"{status} | 얼굴 {face_count}개 | "
                  f"FPS {fps:.1f} | 추론 {inference_ms:.1f} ms")

            frame_count = 0
            start_time = time.perf_counter()

except KeyboardInterrupt:
    print("프로그램 종료")

finally:
    camera.stop()
    camera.close()
