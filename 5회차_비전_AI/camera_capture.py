from picamera2 import Picamera2
import time

# 카메라 객체 생성
camera = Picamera2()

# 사진 촬영 설정
config = camera.create_still_configuration(
    main={"size": (640, 480)}
)
camera.configure(config)

# 카메라 시작
camera.start()

# 자동 노출 및 화이트밸런스 안정화
time.sleep(2)

# 사진 촬영 및 저장
camera.capture_file("test.jpg")
print("사진 저장 완료: test.jpg")

# 카메라 종료
camera.stop()
camera.close()