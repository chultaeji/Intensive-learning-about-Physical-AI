
"""Physical AI 6회차 - ffplay용 사람 검출 영상 전송.

Raspberry Pi B:
    Camera -> MobileNet-SSD -> 검출 결과 표시
    -> JPEG 인코딩 -> TCP 전송

실행:
    python3 person_ffplay.py

Windows PowerShell:
    ffplay -f mjpeg -fflags nobuffer -flags low_delay -framedrop -an tcp://라즈베리파이B_IP:8888

종료:
    Ctrl+C

Flask 및 FFmpeg 서버가 필요하지 않습니다.
"""

import socket
import time

import cv2
from libcamera import controls
from picamera2 import Picamera2

from person_detection import (
    load_model,
    detect_people,
    draw_results,
    FRAME_WIDTH,
    FRAME_HEIGHT,
)


HOST = "0.0.0.0"
PORT = 8888

JPEG_QUALITY = 75


def main():
    print("=" * 50)
    print("Physical AI - Person Detection")
    print("TCP / ffplay 영상 전송")
    print("=" * 50)

    print("\n[1] AI 모델 로딩")
    net = load_model()
    print("모델 로딩 완료")

    print("\n[2] 카메라 초기화")

    camera = Picamera2()

    config = camera.create_video_configuration(
        main={
            "size": (FRAME_WIDTH, FRAME_HEIGHT),
            "format": "RGB888",
        }
    )

    camera.configure(config)

    # Camera Module 3 연속 자동 초점
    camera.set_controls({
        "AfMode": controls.AfModeEnum.Continuous
    })

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1,
    )

    server.bind((HOST, PORT))
    server.listen(1)

    try:
        print("\n[3] Windows 연결 대기")
        print(f"TCP 포트: {PORT}")
        print("Windows에서 ffplay를 실행하세요.")

        connection, address = server.accept()

        with connection:
            connection.setsockopt(
                socket.IPPROTO_TCP,
                socket.TCP_NODELAY,
                1,
            )

            print(f"\n연결 성공: {address}")

            camera.start()
            time.sleep(1.0)

            print("사람 검출 및 영상 전송 시작")
            print("종료: Ctrl+C\n")

            last_print = time.monotonic()
            frame_count = 0

            while True:
                # 1. 카메라 영상 읽기
                frame = camera.capture_array("main")

                # 2. AI 사람 검출
                people = detect_people(net, frame)

                # 3. 사각형과 인원수 표시
                frame = draw_results(frame, people)

                # 4. JPEG 인코딩
                success, encoded = cv2.imencode(
                    ".jpg",
                    frame,
                    [
                        cv2.IMWRITE_JPEG_QUALITY,
                        JPEG_QUALITY,
                    ],
                )

                if not success:
                    continue

                # 5. JPEG 프레임을 TCP로 전송
                # ffplay는 연속 JPEG를 MJPEG로 해석
                try:
                    connection.sendall(encoded.tobytes())

                except (
                    BrokenPipeError,
                    ConnectionResetError,
                ):
                    print("Windows 수신 연결 종료")
                    break

                frame_count += 1

                # 6. 인원수 및 처리 속도 출력
                now = time.monotonic()
                elapsed = now - last_print

                if elapsed >= 1.0:
                    fps = frame_count / elapsed

                    print(
                        f"검출 인원: {len(people)}명 "
                        f"| 처리 속도: {fps:.1f} FPS"
                    )

                    last_print = now
                    frame_count = 0

    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")

    finally:
        if camera.started:
            camera.stop()

        camera.close()
        server.close()

        print("카메라 및 TCP 서버 종료")


if __name__ == "__main__":
    main()
