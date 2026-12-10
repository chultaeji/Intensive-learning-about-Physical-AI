from gpiozero import LED, Button
from time import sleep

# GPIO14: 정논리 LED 출력
led = LED(14, active_high=True)

# GPIO15: 외부 풀다운 회로, HIGH일 때 눌림
button = Button(15, pull_up=None, active_state=True)

while True:
    if button.is_pressed:
        led.on()       # 스위치를 누르면 LED ON
    else:
        led.off()      # 스위치를 놓으면 LED OFF

    sleep(0.01)        # 10ms 간격으로 확인