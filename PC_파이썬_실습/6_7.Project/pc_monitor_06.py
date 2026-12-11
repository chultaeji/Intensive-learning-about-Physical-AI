# 경희대학교 Physical AI | 단계별 PC 모니터링 실습
# 01 → 06 순서로 기능을 누적합니다. 4단계부터 화면 모듈이 필요합니다.
# 이 파일은 카메라 2대(B, C) 화면인 monitor_view_2cam.py를 사용합니다.

import json
import queue
import time
import uuid
import paho.mqtt.client as mqtt
from monitor_view_2cam import MonitorView2Cam

from config import (
    BROKER_HOST,
    BROKER_PORT,
    MQTT_USERNAME,
    MQTT_PASSWORD,
    TOPIC_A,
)


# [카메라 2대] 정면(B)에서 안 보이는 옆·사각지대를 측면(C) 카메라로 함께 확인합니다.
# 토픽은 보드의 person_stream_mqtt.py에 있는 BOARD_TOPICS와 같아야 합니다.
TOPIC_B = "physicalai/team03/wy/telemetry"
TOPIC_C = "physicalai/team03/ho/telemetry"
CAMERA_TOPICS = {TOPIC_B: "b", TOPIC_C: "c"}

B_BOARD_IP = "192.168.1.40"  # B 보드의 실제 IP로 변경
C_BOARD_IP = "192.168.1.17"  # C 보드의 실제 IP로 변경
VIDEO_URLS = {
    "b": f"http://{B_BOARD_IP}:5000/snapshot.jpg",
    "c": f"http://{C_BOARD_IP}:5000/snapshot.jpg",
}

DATA_TIMEOUT = 5.0  # 5초 넘게 받지 못하면 미수신으로 표시


# [3단계 추가] A/B/C 각각 마지막으로 받은 정보를 기억합니다.
latest = {"a": None, "b": None, "c": None}
received_at = {"a": 0.0, "b": 0.0, "c": 0.0}


# [4단계 추가] MQTT 수신 스레드 → Tkinter 화면으로 전달할 통로
events = queue.Queue()


# [6단계 추가] MQTT 연결 여부를 별도로 기억합니다.
mqtt_connected = {"value": False}

# [2단계 추가] MQTT 메시지의 JSON을 Python 딕셔너리로 변환합니다.
def parse_message(topic, payload):
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        print("[오류] JSON 문자열을 해석할 수 없습니다.")
        return None

    if not isinstance(data, dict):
        print("[오류] JSON 객체(딕셔너리)가 아닙니다.")
        return None

    if topic == TOPIC_A:
        if data.get("status") not in ("Normal", "Abnormal"):
            print("[오류] A 보드 status 값을 확인하세요.")
            return None
        return "a", data

    if topic in CAMERA_TOPICS:
        board = CAMERA_TOPICS[topic]
        count = data.get("person_count")
        if type(count) is not int or count < 0:
            print(f"[오류] {board.upper()} 보드 person_count는 0 이상의 정수여야 합니다.")
            return None
        return board, data

    return None

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        mqtt_connected["value"] = False
        events.put(("mqtt", "연결 거부"))
        print("[MQTT] 연결 거부:", reason_code)
        return
    mqtt_connected["value"] = True
    print("[MQTT] Broker 연결 성공")
    events.put(("mqtt", "연결됨"))
    client.subscribe(TOPIC_A)
    client.subscribe(TOPIC_B)
    client.subscribe(TOPIC_C)
    print("[MQTT] A/B/C 세 Topic 구독 신청")

# [6단계 추가] 통신이 끊겨도 MQTT가 자동 재접속을 시도합니다.
def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    mqtt_connected["value"] = False
    events.put(("mqtt", "연결 끊김 / 재접속 중"))

def on_message(client, userdata, msg):
    # [1단계] 원본 MQTT 메시지를 그대로 출력합니다.
    print(msg.topic, msg.payload.decode("utf-8", errors="replace"))

    # [2단계 추가] 수신 문자열에서 실제 AI 결과를 꺼냅니다.
    item = parse_message(msg.topic, msg.payload)
    if item is None:
        return
    board, data = item
    if board == "a":
        print("[A]", data.get("motion"), data["status"],
              data.get("temperature"), data.get("humidity"))
    else:
        print(f"[{board.upper()}] 검출 인원:", data["person_count"])

    # [3단계 추가] 최근 수신 데이터와 수신 시간을 기록합니다.
    latest[board] = data
    received_at[board] = time.monotonic()

    # [4단계 추가] 화면은 MQTT 콜백에서 직접 변경하지 않습니다.
    events.put((board, data))

# [6단계 추가] 수신 여부만 확인합니다. 경보 판단은 하지 않습니다.
def check_timeout(view):
    now = time.monotonic()
    for board in ("a", "b", "c"):
        fresh = (
            mqtt_connected["value"]
            and latest[board] is not None
            and now - received_at[board] <= DATA_TIMEOUT
        )
        view.set_board_online(board, fresh)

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
    client.on_disconnect = on_disconnect
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=30)
    client.loop_start()
    view = MonitorView2Cam()  # [4단계 추가] 카메라 2대용 화면 모듈을 사용합니다.
    # [5단계 추가] 카메라마다 HTTP JPEG 영상 시작
    for board, url in VIDEO_URLS.items():
        view.start_video(board, url)
    try:
        view.run(events, on_tick=check_timeout)  # 1초마다 수신 상태 확인
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
