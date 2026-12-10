
"""Physical AI 6회차 - 웹브라우저 사람 검출 영상.

Raspberry Pi B에서 실행:
    python3 person_stream.py

Windows 브라우저:
    http://라즈베리파이B_IP:5000

기존 person_detection.py의 AI 검출 함수를 재사용합니다.
"""

import time

import cv2
from flask import Flask, Response
from picamera2 import Picamera2
from libcamera import controls


from person_detection import (
    load_model,
    detect_people,
    draw_results,
    FRAME_WIDTH,
    FRAME_HEIGHT,
)

app = Flask(__name__)


def generate_frames():
    """카메라 영상에 사람 검출 결과를 표시하여 전송합니다."""

    net = load_model()
    camera = Picamera2()

    config = camera.create_video_configuration(
        main={
            "size": (FRAME_WIDTH, FRAME_HEIGHT),
            "format": "RGB888",
        }
    )

    camera.configure(config)
    # 연속 자동 초점 활성화
    camera.set_controls({
        "AfMode": controls.AfModeEnum.Continuous
    })
    
    try:
        camera.start()
        time.sleep(1.0)

        print("카메라 영상 스트리밍 시작")

        while True:
            # 카메라 영상 읽기
            frame = camera.capture_array("main")

            # 사람 검출
            people = detect_people(net, frame)

            # 인원수와 검출 위치 표시
            frame = draw_results(frame, people)

            # JPEG로 압축
            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 75],
            )

            if not success:
                continue

            # 웹브라우저로 영상 전송
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + encoded.tobytes()
                + b"\r\n"
            )

    finally:
        camera.stop()
        camera.close()
        print("카메라 스트리밍 종료")


@app.route("/")
def index():
    """웹브라우저에 표시할 페이지."""

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Physical AI - Person Detection</title>
        <style>
            body {
                background: #202020;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
            }
            img {
                width: 90%;
                max-width: 960px;
                height: auto;
            }
        </style>
    </head>
    <body>
        <h2>Physical AI - Person Detection</h2>
        <p>Raspberry Pi B / MobileNet-SSD</p>
        <img src="/video_feed">
    </body>
    </html>
    """


@app.route("/video_feed")
def video_feed():
    """MJPEG 영상 스트림."""

    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


if __name__ == "__main__":
    print("웹브라우저 접속 포트: 5000")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True,
    )
