from gpiozero import LED
from time import sleep

# GPIO14, 정논리: HIGH일 때 LED ON
led = LED(14, active_high=True)

while True:
    led.on()       # LED ON
    sleep(1)       # 1초 대기

    led.off()      # LED OFF
    sleep(1)       # 1초 대기