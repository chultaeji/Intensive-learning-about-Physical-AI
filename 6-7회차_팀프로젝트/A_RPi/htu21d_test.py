# htu21d_test.py
from ria_htu21d import HTU21D
from time import sleep
I2C_CHANNEL = 1
SENSOR_ADDRESS = 0x40
sensor = HTU21D(channel=I2C_CHANNEL, address=SENSOR_ADDRESS)
try:
    while True:
        temperature, humidity = sensor.read_temperature_humidity()
        print(f"온도: {temperature:.2f} °C | 습도: {humidity:.2f} %RH")
        sleep(1)

except KeyboardInterrupt:
    print("\n측정을 종료합니다.")
except OSError as error:
    print(f"I²C 통신 오류: {error}")
finally:
    sensor.close()
