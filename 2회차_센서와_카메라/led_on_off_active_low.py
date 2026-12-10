from gpiozero import LED
from time import sleep

# GPIO14, 정논리: HIGH일 때 LED ON
led14 = LED(14, active_high=True)
# GPIO15, 부논리: LOW일 때 LED ON
led15 = LED(15, active_high=False)

while True:
    led14.on()
    led15.on()
    sleep(2)

    