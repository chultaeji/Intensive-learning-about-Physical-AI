
import cv2
import time
from picamera2 import Picamera2

# 추가 지연시간 (초)
# 0.000 = 지연 없음
# 0.010 = 10ms 추가
# 0.020 = 20ms 추가
EXTRA_DELAY = 0.028

# YuNet 모델
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "", (320, 240), 0.5, 0.3, 5000
)

# 카메라 설정
camera = Picamera2()
config = camera.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)
camera.configure(config)

try:
    camera.start()
    time.sleep(2)

    count = 0
    capture_sum = 0
    resize_sum = 0
    inference_sum = 0
    delay_sum = 0

    start_time = time.perf_counter()

    print(f"추가 지연시간: {EXTRA_DELAY * 1000:.0f}ms")
    print("측정 시작 (종료: Ctrl+C)")

    while True:
        # 1. 프레임 취득
        t0 = time.perf_counter()
        frame = camera.capture_array()
        t1 = time.perf_counter()

        # 2. 이미지 크기 변경
        small = cv2.resize(frame, (320, 240))
        t2 = time.perf_counter()

        # 3. AI 추론
        _, faces = detector.detect(small)
        t3 = time.perf_counter()

        # 4. 인위적인 처리 지연
        time.sleep(EXTRA_DELAY)
        t4 = time.perf_counter()

        # 시간 누적
        capture_sum += t1 - t0
        resize_sum += t2 - t1
        inference_sum += t3 - t2
        delay_sum += t4 - t3
        count += 1

        # 1초마다 평균 출력
        elapsed = t4 - start_time

        if elapsed >= 1.0:
            fps = count / elapsed

            print(
                f"FPS {fps:5.1f} | "
                f"취득 {capture_sum/count*1000:5.1f}ms | "
                f"크기변경 {resize_sum/count*1000:4.1f}ms | "
                f"추론 {inference_sum/count*1000:5.1f}ms | "
                f"추가지연 {delay_sum/count*1000:5.1f}ms | "
                f"전체 {elapsed/count*1000:5.1f}ms"
            )

            count = 0
            capture_sum = 0
            resize_sum = 0
            inference_sum = 0
            delay_sum = 0
            start_time = time.perf_counter()

except KeyboardInterrupt:
    print("\n프로그램 종료")

finally:
    camera.stop()
    camera.close()
