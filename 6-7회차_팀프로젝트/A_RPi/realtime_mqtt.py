# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] 확정된 설비 상태와 온습도를 PC로 보낸다.
# ======================================================================
"""경희대 Physical AI 7회차: A 보드(bach) 센서 AI 결과 MQTT 발행.

6회차 프로그램을 재사용합니다.
- realtime_inference.py: 50Hz IMU 수집, 2초 윈도우, 1초마다 RF 추론
- realtime_inference_sensor.py: HTU21D 온습도 측정 (별도 스레드)
- 이 파일: 확정된 동작/상태/온습도를 JSON으로 MQTT 발행

실행: python3 realtime_mqtt.py
준비: sudo apt install -y python3-paho-mqtt
      (가상환경이라면 pip install 'paho-mqtt>=2,<3')
"""

import json
import threading
import time
import uuid

import paho.mqtt.client as mqtt

from realtime_inference import RATE, SlidingClassifier, load_model
from realtime_inference_sensor import ClimateReader
from ria_mpu6050_6500 import MPU6050_6500


# ========== MQTT 설정: 수업에서 조별로 변경 ==========
BROKER_HOST = "192.168.1.12"     # PC의 config.py와 같은 브로커 IP
BROKER_PORT = 1883
MQTT_TOPIC = "physicalai/team03/a/telemetry"   # config.py의 TOPIC_A와 같아야 한다
MQTT_USERNAME = ""    # 본인 MQTT 계정 (GitHub에 올리지 않는다)
MQTT_PASSWORD = ""    # 본인 MQTT 비밀번호 (GitHub에 올리지 않는다)
# ==================================================


# [설계 의도] 통신이 끊겨도 센서 측정과 판단은 멈추지 않게 분리했다.
class MqttPublisher:
    """백그라운드에서 연결을 유지하고 끊기면 자동 재접속합니다."""

    def __init__(self, broker, port, topic, username, password):
        self.topic = topic
        self.connected = threading.Event()

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"bach-{uuid.uuid4().hex[:10]}",
            protocol=mqtt.MQTTv311,
        )
        if username:
            self.client.username_pw_set(username, password)

        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_connect_fail = self._on_connect_fail
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)
        self.client.connect_async(broker, port=port, keepalive=30)

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            self.connected.clear()
            print(f"[MQTT] 브로커 연결 거부: {reason_code}")
        else:
            self.connected.set()
            print(f"[MQTT] 연결 성공 / topic={self.topic}")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()
        if reason_code.is_failure:
            print(f"[MQTT] 연결 끊김: {reason_code} / 자동 재접속 시도")
        else:
            print("[MQTT] 연결 종료")

    def _on_connect_fail(self, client, userdata):
        self.connected.clear()
        print("[MQTT] 브로커 접속 실패 / 자동 재시도 중")

    def start(self):
        self.client.loop_start()

    def publish(self, result):
        """연결된 경우에만 JSON 발행 요청 (과거 메시지는 쌓지 않음)."""
        # 끊긴 동안의 값을 나중에 몰아서 보내면 지난 상태를 현재로 오해할 수 있다.
        # 그래서 쌓아 두지 않고 버린다.
        if not self.connected.is_set():
            return

        message = json.dumps(result, ensure_ascii=False)
        info = self.client.publish(
            self.topic,
            message,
            qos=0,
            retain=False,
        )
        if info.rc == mqtt.MQTT_ERR_SUCCESS:
            print(message, flush=True)  # 발행 요청 접수; 수신 보증은 아님
        else:
            print(f"[MQTT] 발행 요청 실패: {mqtt.error_string(info.rc)}")

    def stop(self):
        self.connected.clear()
        self.client.disconnect()
        self.client.loop_stop()


def run_live():
    """6회차의 동작 분류 + 온습도 결과를 7회차 MQTT로 발행합니다."""
    classifier = SlidingClassifier(load_model())
    publisher = MqttPublisher(
        BROKER_HOST, BROKER_PORT, MQTT_TOPIC, MQTT_USERNAME, MQTT_PASSWORD
    )
    sensor = None
    climate = None

    try:
        sensor = MPU6050_6500()
        climate = ClimateReader()  # 6회차 파일의 온습도 측정 기능 재사용
        climate.start()
        publisher.start()

        print("A 보드 실시간 추론 + MQTT 발행 시작 (종료: Ctrl+C)")
        print(f"브로커: {BROKER_HOST}:{BROKER_PORT} / 토픽: {MQTT_TOPIC}")

        start = time.perf_counter()
        i = 0
        while True:
            wait = start + i / RATE - time.perf_counter()
            if wait > 0:
                time.sleep(wait)

            seconds = time.perf_counter() - start
            outcome = classifier.add_sample(seconds, sensor.read_all())

            if outcome is not None and outcome["confirmed"] is not None:
                temperature, humidity = climate.latest()
                # 경보 판단의 기준은 motion/status이고, 온습도는 현장 환경 참고 값이다.
                result = {
                    "motion": outcome["confirmed"],
                    "status": outcome["status"],
                    "temperature": temperature,
                    "humidity": humidity,
                }
                publisher.publish(result)

            i += 1

    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")
    finally:
        publisher.stop()
        if climate is not None:
            climate.close()
        if sensor is not None:
            sensor.close()
        print("센서 및 MQTT 정리 완료")


if __name__ == "__main__":
    run_live()

