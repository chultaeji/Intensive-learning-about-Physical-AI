# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] 세 보드의 값을 받아 검사하고, 최신 값만 화면으로 넘긴다.
# ======================================================================
# 경희대학교 Physical AI | 단계별 PC 모니터링 실습
# 07단계: 06단계에 카메라 보드(C)를 1대 더 추가합니다.
#   A 보드: 동작 분류 + 온습도 (MQTT)
#   B 보드: 사람 검출 인원수 (MQTT) + 검출 영상 (HTTP)
#   C 보드: 사람 검출 인원수 (MQTT) + 검출 영상 (HTTP)
# 화면 모듈은 monitor_view_2cam.py를 사용합니다.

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
    TOPIC_B,
    TOPIC_C,
    B_BOARD_IP,
    C_BOARD_IP,
)


# [7단계 변경] 카메라 보드별 토픽과 영상 주소
# [설계 의도] 정면 카메라(B)만으로는 옆이나 사각지대의 사람을 놓칠 수 있다.
# 그래서 측면 카메라(C)를 추가했다. 두 보드는 같은 형식으로 값을 보내므로
# 아래 표에 한 줄만 더하면 카메라를 더 늘릴 수 있다.
CAMERA_TOPICS = {
    TOPIC_B: "b",
    TOPIC_C: "c",
}
# 숫자는 MQTT, 영상은 HTTP로 나눠 받는다.
# 용량이 큰 영상이 상태 값 전달을 방해하지 않게 하려는 구조다.
VIDEO_URLS = {
    "b": f"http://{B_BOARD_IP}:5000/snapshot.jpg",
    "c": f"http://{C_BOARD_IP}:5000/snapshot.jpg",
}
BOARDS = ("a", "b", "c")

# [설계 의도] '0명'과 '값이 오지 않음'은 전혀 다른 상황이다.
# 5초 넘게 새 값이 없으면 사람이 없다고 보지 않고 미수신으로 처리한다.
DATA_TIMEOUT = 5.0  # 5초 넘게 받지 못하면 미수신으로 표시


# [3단계] A/B/C 각각 마지막으로 받은 정보를 기억합니다.
latest = {board: None for board in BOARDS}
received_at = {board: 0.0 for board in BOARDS}

# [4단계] MQTT 수신 스레드 → Tkinter 화면으로 전달할 통로
# 수신과 화면 갱신을 분리해, 메시지가 몰려도 화면이 꼬이지 않게 한다.
events = queue.Queue()

# [6단계] MQTT 연결 여부를 별도로 기억합니다.
mqtt_connected = {"value": False}


# [2단계] MQTT 메시지의 JSON을 Python 딕셔너리로 변환합니다.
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

    # [7단계 변경] B, C 보드는 같은 형식이므로 함께 검사합니다.
    if topic in CAMERA_TOPICS:
        board = CAMERA_TOPICS[topic]
        count = data.get("person_count")
        # 잘못된 값이 '0명'처럼 표시되지 않도록 0 이상의 정수만 통과시킨다.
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
    client.subscribe(TOPIC_C)  # [7단계 추가]
    print("[MQTT] A/B/C 세 Topic 구독 신청")


# [6단계] 통신이 끊겨도 MQTT가 자동 재접속을 시도합니다.
def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    mqtt_connected["value"] = False
    events.put(("mqtt", "연결 끊김 / 재접속 중"))


def on_message(client, userdata, msg):
    # [1단계] 원본 MQTT 메시지를 그대로 출력합니다.
    print(msg.topic, msg.payload.decode("utf-8", errors="replace"))

    # [2단계] 수신 문자열에서 실제 AI 결과를 꺼냅니다.
    item = parse_message(msg.topic, msg.payload)
    if item is None:
        return
    board, data = item
    if board == "a":
        print("[A]", data.get("motion"), data["status"],
              data.get("temperature"), data.get("humidity"))
    else:
        print(f"[{board.upper()}] 검출 인원:", data["person_count"])

    # [3단계] 최근 수신 데이터와 수신 시간을 기록합니다.
    latest[board] = data
    # 받은 시각도 함께 저장해야 이 값이 아직 유효한지 판단할 수 있다.
    received_at[board] = time.monotonic()

    # [4단계] 화면은 MQTT 콜백에서 직접 변경하지 않습니다.
    events.put((board, data))


# [6단계] 수신 여부만 확인합니다. 경보 판단은 하지 않습니다.
# [다음 단계 설계안 - 아직 구현하지 않음]
#   설비 이상 + B 또는 C에서 1명 이상 -> 경보음, 설비 정지
#   설비 이상 + B와 C 모두 0명       -> 담당자에게 알림
#   미수신인 보드가 있으면 0명으로 간주하지 않는다.
def check_timeout(view):
    now = time.monotonic()
    for board in BOARDS:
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

    view = MonitorView2Cam()
    # [7단계 변경] 카메라 보드 2대의 HTTP 영상을 각각 시작합니다.
    for board, url in VIDEO_URLS.items():
        view.start_video(board, url)

    try:
        view.run(events, on_tick=check_timeout)  # 1초마다 수신 상태 확인
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
