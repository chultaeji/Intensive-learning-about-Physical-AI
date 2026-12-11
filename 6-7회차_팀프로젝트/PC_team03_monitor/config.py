# config.py
# team03 PC 모니터 공통 설정
# 각자 바꿀 곳: MQTT_USERNAME, MQTT_PASSWORD 두 줄만 (본인 계정)

BROKER_HOST = "192.168.1.12"
BROKER_PORT = 1883

MQTT_USERNAME = ""    # 본인 MQTT 계정
MQTT_PASSWORD = ""    # 본인 MQTT 비밀번호

# ---- 아래는 팀 공통 값: 바꾸지 마세요 ----
TOPIC_A = "physicalai/team03/a/telemetry"     # A 보드 (동작 분류 + 온습도)
TOPIC_B = "physicalai/team03/wy/telemetry"    # B 보드 (카메라, 192.168.1.40)
TOPIC_C = "physicalai/team03/ho/telemetry"     # C 보드 (카메라, 192.168.1.17)

B_BOARD_IP = "192.168.1.40"
C_BOARD_IP = "192.168.1.17"
