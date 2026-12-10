"""6회차 - MobileNet-SSD 사람 검출 기초."""
# 카메라에서 한 프레임을 가져와 사람을 검출하는 기초 실습용 프로그램

from pathlib import Path
import time
import cv2
from picamera2 import Picamera2


# 1. MobileNet-SSD 모델 파일 불러오기
MODEL_DIR = Path(__file__).resolve().parent / "models"

prototxt = MODEL_DIR / "deploy.prototxt"
weights = MODEL_DIR / "mobilenet_iter_73000.caffemodel"

net = cv2.dnn.readNetFromCaffe(
    str(prototxt), str(weights)
)


# 2. 카메라 영상 한 장 얻기
camera = Picamera2()

try:
    config = camera.create_video_configuration(
        main={"size": (640, 480), "format": "RGB888"}
    )

    camera.configure(config)
    camera.start()

    time.sleep(1)

    frame = camera.capture_array()

finally:
    camera.close()

print("카메라 영상 크기:", frame.shape)


# 3. 영상 데이터를 Blob으로 변환하기
blob = cv2.dnn.blobFromImage(
    frame,
    scalefactor=1.0 / 127.5,
    size=(300, 300),
    mean=(127.5, 127.5, 127.5),
    swapRB=False,
    crop=False,
)

net.setInput(blob)


# 4. AI 추론 실행하기
detections = net.forward()

print("추론 결과 배열 크기:", detections.shape)


# 5. 사람(person)만 선택하기
PERSON_ID = 15
THRESHOLD = 0.50

people = []

for i in range(detections.shape[2]):
    class_id = int(detections[0, 0, i, 1])
    confidence = float(detections[0, 0, i, 2])

    if class_id == PERSON_ID and confidence >= THRESHOLD:
        people.append(i)

print("검출 인원:", len(people))
