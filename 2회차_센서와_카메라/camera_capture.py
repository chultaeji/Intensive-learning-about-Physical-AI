from time import sleep
from picamera2 import Picamera2

# 카메라 객체 생성
camera = Picamera2()

try:
    # 사진 촬영 설정: 1920 × 1080
    config = camera.create_still_configuration(
        main={"size": (1920, 1080)}
    )
    camera.configure(config)

    # 카메라 시작
    camera.start()

    # 자동 노출과 화이트 밸런스가 안정되도록 대기
    sleep(2)

    # 사진 촬영 및 저장
    camera.capture_file("photo_01.jpg")
    print("사진 저장 완료: photo_01.jpg")

finally:
    # 카메라 사용 종료 및 자원 반환
    camera.close()