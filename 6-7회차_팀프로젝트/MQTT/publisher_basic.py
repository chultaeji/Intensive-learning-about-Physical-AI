import time
import paho.mqtt.client as mqtt

# MQTT 브로커 주소
# localhost는 현재 프로그램이 실행되는 컴퓨터를 의미
BROKER = 'localhost'

# 메시지를 발행할 토픽(Topic)
TOPIC = 'khu/test/python'

# MQTT 클라이언트 객체 생성
# VERSION2는 MQTT 콜백 함수의 API 버전을 지정
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

# MQTT 브로커에 연결
# 1883: MQTT 기본 포트 번호
# 60: 연결 유지 시간(Keep Alive), 단위는 초
client.connect(BROKER, 1883, 60)

# MQTT 네트워크 통신을 별도 스레드에서 처리
client.loop_start()

# 브로커 연결이 완료될 시간을 잠시 확보
time.sleep(1)

# 5개의 메시지를 1초 간격으로 발행
for n in range(5):

    # 전송할 문자열 생성
    # Test 1, Test 2, ... Test 5
    message = f'Test {n+1}'

    # 지정한 토픽으로 메시지 발행
    client.publish(TOPIC, message)

    # 터미널에 발행한 내용 표시
    print('보낸 내용 :', message)

    # 다음 메시지를 보내기 전에 1초 대기
    time.sleep(1)

# MQTT 브로커와 연결 종료
client.disconnect()

# MQTT 네트워크 처리 스레드 종료
client.loop_stop()
