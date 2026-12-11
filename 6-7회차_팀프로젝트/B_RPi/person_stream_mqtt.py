# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] 사람 검출 결과를 인원수(MQTT)와 영상(HTTP)으로 나눠 보낸다. (B·C 공통)
# ======================================================================
"""경희대학교 Physical AI 6회차 - B 보드 사람 검출 + MQTT + 영상 스트리밍.

기존 person_detection.py의 load_model(), detect_people(), draw_results() 재사용.

실행 (Raspberry Pi 5):
    python3 person_stream_mqtt.py b    # B 보드 (정면 카메라)
    python3 person_stream_mqtt.py c    # C 보드 (측면 카메라)

PC 웹브라우저:
    http://보드_IP:5000/

향후 PC Python 모니터링 프로그램:
    MQTT topic: 아래 BOARD_TOPICS 참고
    MJPEG:      http://보드_IP:5000/video_feed
    JPEG 1장:   http://보드_IP:5000/snapshot.jpg

발행하는 JSON 및 터미널 출력:
    {"person_count": 2}

주의: 기존 person_stream.py와 동시에 실행하지 마세요.
"""

from __future__ import annotations

import argparse
import json
import logging
import threading
import time
import uuid

import cv2
import paho.mqtt.client as mqtt
from flask import Flask, Response
from libcamera import controls
from picamera2 import Picamera2

from person_detection import (
    FRAME_HEIGHT,
    FRAME_WIDTH,
    detect_people,
    draw_results,
    load_model,
)


# ========== MQTT 설정 (A 보드와 같은 브로커 사용) ==========
BROKER_HOST = "192.168.1.12"  # PC의 config.py와 같은 브로커 IP
BROKER_PORT = 1883
# [설계 의도] B와 C는 같은 코드를 쓰고, 실행할 때 어느 보드인지만 고른다.
# 토픽은 PC의 config.py에 있는 TOPIC_B, TOPIC_C와 같아야 한다.
BOARD_TOPICS = {
    "b": "physicalai/team03/wy/telemetry",
    "c": "physicalai/team03/ho/telemetry",
}
MQTT_USERNAME = ""    # 본인 MQTT 계정 (GitHub에 올리지 않는다)
MQTT_PASSWORD = ""    # 본인 MQTT 비밀번호 (GitHub에 올리지 않는다)
# ========================================================

HTTP_PORT = 5000
# [설계 의도] 검출은 가능한 한 빠르게, 인원수 전송은 1초마다 한다.
# 카메라가 멈췄는데 예전 인원수를 계속 보내면 위험하므로
# 3초 넘게 새 결과가 없으면 전송을 멈춘다.
PUBLISH_INTERVAL = 1.0  # 초
DATA_TIMEOUT = 3.0      # 검출 결과가 3초 이상 갱신되지 않으면 발행 중단
JPEG_QUALITY = 75

app = Flask(__name__)
logging.getLogger("werkzeug").setLevel(logging.ERROR)  # HTTP 접속 로그 숨김


# [설계 의도] 카메라는 한 프로그램만 열 수 있다.
# 그래서 검출은 한 번만 하고, 그 결과를 MQTT와 HTTP가 함께 쓰게 했다.
class SharedDetection:
    """하나의 카메라 작업 결과를 MQTT와 HTTP가 공유합니다."""

    def __init__(self):
        self.condition = threading.Condition()
        self.jpeg = None
        self.person_count = None
        self.updated_at = 0.0
        self.sequence = 0
        self.stopped = False

    def update(self, jpeg: bytes, person_count: int):
        with self.condition:
            self.jpeg = jpeg
            self.person_count = person_count
            self.updated_at = time.monotonic()
            self.sequence += 1
            self.condition.notify_all()

    def latest_count(self):
        with self.condition:
            if (self.person_count is None or
                    time.monotonic() - self.updated_at > DATA_TIMEOUT):
                return None
            return self.person_count

    def latest_jpeg(self):
        with self.condition:
            if (self.jpeg is None or
                    time.monotonic() - self.updated_at > DATA_TIMEOUT):
                return None
            return self.jpeg

    def wait_next(self, old_sequence: int):
        with self.condition:
            self.condition.wait_for(
                lambda: self.sequence > old_sequence or self.stopped,
                timeout=2.0,
            )
            if self.stopped:
                return None
            if (self.sequence == old_sequence or
                    time.monotonic() - self.updated_at > DATA_TIMEOUT):
                return None
            return self.sequence, self.jpeg

    def stop(self):
        with self.condition:
            self.stopped = True
            self.condition.notify_all()


state = SharedDetection()
stop_event = threading.Event()


# 영상을 보는 사람이 없어도 검출은 계속한다.
# 관제 화면을 닫아 두어도 인원수는 계속 전달되어야 하기 때문이다.
def camera_worker():
    """브라우저 접속 여부와 무관하게 항상 사람을 검출합니다."""
    camera = None
    started = False

    try:
        net = load_model()
        camera = Picamera2()
        config = camera.create_video_configuration(
            main={"size": (FRAME_WIDTH, FRAME_HEIGHT), "format": "RGB888"}
        )
        camera.configure(config)
        camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})
        camera.start()
        started = True
        time.sleep(1.0)
        print("[Camera] 사람 검출 시작", flush=True)

        while not stop_event.is_set():
            frame = camera.capture_array("main")
            people = detect_people(net, frame)
            person_count = len(people)

            display = draw_results(frame, people)
            ok, encoded = cv2.imencode(
                ".jpg", display, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
            )
            if ok:
                state.update(encoded.tobytes(), person_count)

    except Exception as exc:
        print(f"[Camera] 오류: {exc}", flush=True)
        # 오류가 났는데도 이전 인원수를 계속 발행하지 않도록 합니다.
        stop_event.set()
        state.stop()

    finally:
        if camera is not None:
            if started:
                camera.stop()
            camera.close()
        print("[Camera] 종료", flush=True)


class MqttPublisher:
    """MQTT 인증, 발행 및 자동 재접속."""

    def __init__(self, board: str):
        self.topic = BOARD_TOPICS[board]
        self.connected = threading.Event()
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"camera-{board}-{uuid.uuid4().hex[:10]}",
            protocol=mqtt.MQTTv311,
        )
        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_connect_fail = self._on_connect_fail
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)
        self.client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=30)

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            self.connected.clear()
            print(f"[MQTT] 연결 거부: {reason_code}", flush=True)
        else:
            self.connected.set()
            print("[MQTT] 브로커 연결 성공", flush=True)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected.clear()
        if reason_code.is_failure:
            print("[MQTT] 연결 끊김, 자동 재접속 시도", flush=True)

    def _on_connect_fail(self, client, userdata):
        self.connected.clear()
        print("[MQTT] 접속 실패, 재시도 중", flush=True)

    def start(self):
        self.client.loop_start()

    def publish_count(self, count: int):
        if not self.connected.is_set():
            return
        payload = json.dumps({"person_count": count}, ensure_ascii=False)
        info = self.client.publish(self.topic, payload, qos=0, retain=False)
        if info.rc == mqtt.MQTT_ERR_SUCCESS:
            # 발행 요청에 사용한 바로 그 JSON 문자열을 터미널에도 출력
            print(payload, flush=True)
        else:
            print(f"[MQTT] 발행 실패: {mqtt.error_string(info.rc)}", flush=True)

    def stop(self):
        self.connected.clear()
        self.client.disconnect()
        self.client.loop_stop()


def mqtt_worker(publisher: MqttPublisher):
    """최신 사람 수를 1초마다 발행 (브라우저 접속과 독립적)."""
    while not stop_event.is_set():
        start = time.monotonic()
        count = state.latest_count()
        # 0명은 정상적인 검출 결과라 보내고, None은 알 수 없는 상태라 보내지 않는다.
        if count is not None:  # 0명도 정상적인 데이터이므로 전송
            publisher.publish_count(count)
        elapsed = time.monotonic() - start
        stop_event.wait(max(0.0, PUBLISH_INTERVAL - elapsed))


def generate_frames():
    """여러 PC가 접속해도 하나의 카메라 검출 결과를 공유합니다."""
    sequence = 0
    while not stop_event.is_set():
        item = state.wait_next(sequence)
        if item is None:
            continue
        sequence, jpeg = item
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")


@app.route("/")
def index():
    return """<!DOCTYPE html>
<html lang="ko">
<head><meta charset="utf-8"><title>Physical AI - Person Detection</title>
<style>body{background:#202020;color:white;font-family:Arial;text-align:center}
img{width:90%;max-width:960px;height:auto}</style></head>
<body><h2>Physical AI - Person Detection</h2>
<p>Raspberry Pi / MobileNet-SSD</p><img src="/video_feed"></body>
</html>"""


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/snapshot.jpg")
def snapshot():
    """PC Python에서 필요할 때 최신 한 장을 가져오도록 제공."""
    jpeg = state.latest_jpeg()
    if jpeg is None:
        return Response("영상 준비 중", status=503, mimetype="text/plain")
    return Response(jpeg, mimetype="image/jpeg")


def main():
    parser = argparse.ArgumentParser(description="사람 검출 + MQTT + 영상 전송")
    parser.add_argument("board", choices=BOARD_TOPICS, help="b: 정면, c: 측면")
    board = parser.parse_args().board

    publisher = MqttPublisher(board)
    camera_thread = threading.Thread(target=camera_worker, daemon=True)
    publish_thread = threading.Thread(
        target=mqtt_worker, args=(publisher,), daemon=True
    )

    try:
        publisher.start()
        camera_thread.start()
        publish_thread.start()

        print(f"[MQTT] Broker: {BROKER_HOST}:{BROKER_PORT}")
        print(f"[MQTT] Topic:  {publisher.topic}")
        print(f"[HTTP] http://보드_IP:{HTTP_PORT}/")
        print("[HTTP] /video_feed (연속 영상), /snapshot.jpg (단일 JPEG)")
        print("종료: Ctrl+C\n")

        # Flask는 HTTP 서버 역할만 수행하며 카메라를 직접 다루지 않습니다.
        app.run(host="0.0.0.0", port=HTTP_PORT, debug=False,
                threaded=True, use_reloader=False)

    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")

    finally:
        stop_event.set()
        state.stop()
        publish_thread.join(timeout=3)
        publisher.stop()
        camera_thread.join(timeout=5)
        print("프로그램 종료")


if __name__ == "__main__":
    main()

