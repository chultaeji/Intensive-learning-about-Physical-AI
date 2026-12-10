
# worker_face_monitor.py
# YuNet 얼굴 검출 + 5초 미검출 경보 + Windows PC 영상 전송

import cv2
import socket
import time
from picamera2 import Picamera2
from libcamera import controls
from gpiozero import LED

# 1. 실습 설정
WIDTH = 1024
HEIGHT = 768
FPS = 30
PORT = 8888
WARNING_SECONDS = 5.0

# 2. YuNet 모델과 LED 준비
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "", (320, 240), 0.5, 0.3, 5000
)
led = LED(14)
led.off()

# 3. 카메라 설정
camera = Picamera2()
config = camera.create_video_configuration(
    main={"size": (WIDTH, HEIGHT), "format": "RGB888"},
    controls={"FrameRate": FPS}
)
camera.configure(config)

# 4. FFplay 연결을 기다리는 TCP 서버
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", PORT))
server.listen(1)

client = None
camera_started = False
no_face_start = None
last_status = ""

try:
    print("PC에서 FFplay로 접속하세요. (TCP 8888)")
    client, address = server.accept()
    print("접속된 PC:", address[0])

    # 연속 자동초점을 먼저 설정하고 카메라 시작
    camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})
    camera.start()
    camera_started = True
    time.sleep(2)
    print("작업자 얼굴 모니터링 시작 (종료: Ctrl+C)")

    while True:
        # 5. 카메라 영상에서 얼굴 검출
        frame = camera.capture_array()
        small = cv2.resize(frame, (320, 240))
        _, faces = detector.detect(small)
        face_count = 0 if faces is None else len(faces)

        # 6. 연속 미검출 시간으로 상태 판단
        now = time.perf_counter()
        if face_count > 0:
            no_face_start = None
            missing = 0.0
            status = "NORMAL"
        else:
            if no_face_start is None:
                no_face_start = now
            missing = now - no_face_start
            if missing >= WARNING_SECONDS:
                status = "WARNING"
            else:
                status = "WAITING"

        # 7. 상태 변화에 따라 LED 제어
        if status != last_status:
            print(f"상태 변경: {status} (미검출 {missing:.1f}초)")
            if status == "WARNING":
                led.on()
            else:
                led.off()
            last_status = status

        # 8. 검출된 얼굴에 사각형 표시
        height, width = frame.shape[:2]
        if faces is not None:
            for face in faces:
                x, y, w, h = face[:4]
                x = int(x * width / 320)
                y = int(y * height / 240)
                w = int(w * width / 320)
                h = int(h * height / 240)
                cv2.rectangle(frame, (x, y), (x + w, y + h),
                              (0, 255, 0), 2)

        # 9. PC 영상에 상태와 미검출 시간 표시
        if status == "WARNING":
            color = (0, 0, 255)       # 빨간색
        elif status == "WAITING":
            color = (0, 255, 255)     # 노란색
        else:
            color = (0, 255, 0)       # 초록색

        cv2.putText(frame, f"STATUS: {status}", (20, 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        cv2.putText(frame, f"NO FACE: {missing:.1f} s", (20, 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        # 10. JPEG 압축 후 Windows PC에 전송
        # 아래 코드에서 70을 80, 90 등으로 키우면 화질은 개선되나
        # 전송할 데이터량 증가
        success, jpg = cv2.imencode(
            ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70]
        )
        if success:
            client.sendall(jpg.tobytes())

except KeyboardInterrupt:
    print("프로그램 종료")
except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
    print("PC와의 연결이 종료되었습니다.")
finally:
    led.off()
    led.close()
    if camera_started:
        camera.stop()
    camera.close()
    if client is not None:
        client.close()
    server.close()
