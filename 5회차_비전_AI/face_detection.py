import cv2
import time

# 원본 사진 읽기
image = cv2.imread("test.jpg")

if image is None:
    raise FileNotFoundError("test.jpg 파일을 확인하세요.")

height, width = image.shape[:2]

# 얼굴 검출용 입력 이미지
small = cv2.resize(image, (320, 240))

# YuNet 모델 생성
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx",
    "",
    (320, 240),
    0.5,
    0.3,
    5000
)

# 얼굴 검출 및 시간 측정
start = time.perf_counter()
_, faces = detector.detect(small)
elapsed = time.perf_counter() - start

count = 0

if faces is not None:
    for face in faces:
        x, y, w, h = face[:4]
        confidence = face[-1]

        # 원본 해상도로 좌표 변환
        x = int(x * width / 320)
        y = int(y * height / 240)
        w = int(w * width / 320)
        h = int(h * height / 240)

        cv2.rectangle(
            image, (x, y), (x+w, y+h),
            (0, 255, 0), 2
        )

        count += 1
        print(f"Face: {confidence:.2f}")

cv2.imwrite("face_result.jpg", image)

print(f"검출된 얼굴 수: {count}")
print(f"AI 추론시간: {elapsed:.3f}초")
print("결과 저장: face_result.jpg")