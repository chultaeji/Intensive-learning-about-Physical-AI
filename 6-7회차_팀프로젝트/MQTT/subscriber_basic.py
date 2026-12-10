# subscriber_basic.py
import paho.mqtt.client as mqtt
TOPIC = 'khu/test/python'       # 구독할 토픽(Topic) 지정

# 구독한 토픽으로 메시지가 도착하면 자동 실행되는 함수
def on_message(client, userdata, msg):
    # 수신한 메시지는 bytes 형태이므로 문자열로 변환
    text = msg.payload.decode('utf-8')
    # 메시지가 도착한 토픽과 내용을 출력
    print(msg.topic, text)


# MQTT 브로커에 연결되면 자동 실행되는 함수
def on_connect(client, userdata, flags, reason_code, properties):
    # 브로커 연결에 성공했는지 확인
    if not reason_code.is_failure:
        # 지정한 토픽의 메시지를 구독하도록 요청
        client.subscribe(TOPIC)


# MQTT 클라이언트 객체 생성
# VERSION2는 콜백 함수의 API 버전을 지정
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

# MQTT 연결 성공 시 실행할 함수 등록
client.on_connect = on_connect

# 메시지가 도착했을 때 실행할 함수 등록
client.on_message = on_message

# MQTT 브로커에 연결
# localhost: 현재 컴퓨터
# 1883: MQTT 기본 포트
# 60: Keep Alive 시간(초)
client.connect('localhost', 1883, 60)

try:
    # MQTT 메시지 수신을 계속 처리
    # 메시지가 도착하면 on_message()가 자동 실행됨
    # Ctrl+C를 누르기 전까지 계속 실행
    client.loop_forever()

except KeyboardInterrupt:
    # 사용자가 Ctrl+C를 누르면 실행
    print('종료')

finally:
    # MQTT 브로커 연결 종료
    client.disconnect()
