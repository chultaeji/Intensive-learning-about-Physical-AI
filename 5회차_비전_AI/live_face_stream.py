
# live_face_stream.py

import cv2
import socket
import time
from picamera2 import Picamera2
from libcamera import controls

# 1. 영상 설정
WIDTH = 640
HEIGHT = 480
FPS = 15
PORT = 8888

# 2. YuNet 얼굴 검출 모델
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "", (320, 240), 0.5, 0.3, 5000
)

# 3. 카메라 설정
camera = Picamera2()

config = camera.create_video_configuration(
    main={"size": (WIDTH, HEIGHT), "format": "RGB888"},
    controls={"FrameRate": FPS}
)
camera.configure(config)
camera.set_controls({
    "AfMode": controls.AfModeEnum.Continuous
})

# 4. TCP 서버 준비
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", PORT))
server.listen(1)

client = None
camera_started = False
last_status = ""

try:
    print("PC의 FFplay 접속 대기 중...")

    client, address = server.accept()
    print("접속된 PC:", address[0])

    camera.start()
    camera_started = True
    time.sleep(2)

    print("실시간 얼굴 검출 영상 전송 시작")
    print("종료: Ctrl+C")

    while True:
        # 5. 카메라 영상 취득
        frame = camera.capture_array()

        # AI 입력 크기(320x240)로 축소
        small = cv2.resize(frame, (320, 240))

        # YuNet 얼굴 검출
        _, faces = detector.detect(small)

        # 6. 얼굴 검출 상태 판단
        if faces is None:
            status = "NO FACE"
            color = (0, 0, 255)  # 빨간색

        else:
            status = "FACE"
            color = (0, 255, 0)  # 초록색

            # 원본 영상 크기에 맞춰 좌표 변환
            height, width = frame.shape[:2]
            scale_x = width / 320
            scale_y = height / 240

            for face in faces:
                x, y, w, h = face[:4]

                x = int(x * scale_x)
                y = int(y * scale_y)
                w = int(w * scale_x)
                h = int(h * scale_y)

                # 얼굴 위치에 사각형 표시
                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    color, 2
                )

        # 7. 얼굴 검출 상태를 영상에 표시
        cv2.putText(
            frame, status, (10, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1, color, 2
        )

        # 상태가 변경되었을 때만 터미널에 출력
        if status != last_status:
            print("상태 변경:", status)
            last_status = status

        # 8. JPEG 압축 후 PC로 전송
        success, jpg = cv2.imencode(
            ".jpg", frame,
            [cv2.IMWRITE_JPEG_QUALITY, 70]
        )

        if success:
            client.sendall(jpg.tobytes())

except KeyboardInterrupt:
    print("프로그램 종료")

except (BrokenPipeError, ConnectionResetError):
    print("PC와의 연결이 종료되었습니다.")

finally:
    if camera_started:
        camera.stop()

    camera.close()

    if client is not None:
        client.close()

    server.close()
