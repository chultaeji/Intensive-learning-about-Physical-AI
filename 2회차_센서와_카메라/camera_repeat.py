from time import sleep
from picamera2 import Picamera2

camera = Picamera2()

try:
    config = camera.create_still_configuration(
        main={"size": (1920, 1080)}
    )
    camera.configure(config)
    camera.start()

    # 자동 노출과 화이트 밸런스 안정화
    sleep(2)

    for number in range(1, 6):
        filename = f"photo_{number:02d}.jpg"

        camera.capture_file(filename)
        print(f"{number}/5 촬영 완료: {filename}")

        # 마지막 촬영 이후에는 대기하지 않음
        if number < 5:
            sleep(1)

finally:
    camera.close()