# 경희대학교 Physical AI | 단계별 PC 모니터링 실습
# 01 → 06 순서로 기능을 누적합니다. 4단계부터 monitor_view.py가 필요합니다.

import time
import uuid
import paho.mqtt.client as mqtt

from config import (
    BROKER_HOST,
    BROKER_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    TOPIC_A,
    TOPIC_B,
)

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print("[MQTT] 연결 거부:", reason_code)
        return
    print("[MQTT] Broker 연결 성공")
    client.subscribe(TOPIC_A)
    client.subscribe(TOPIC_B)
    print("[MQTT] A/B 두 Topic 구독 신청")

def on_message(client, userdata, msg):
    # [1단계] 원본 MQTT 메시지를 그대로 출력합니다.
    print(msg.topic, msg.payload.decode("utf-8", errors="replace"))

def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"student-monitor-{uuid.uuid4().hex[:8]}",
        protocol=mqtt.MQTTv311,
    )
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=30)
    client.loop_start()
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n프로그램 종료")
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
