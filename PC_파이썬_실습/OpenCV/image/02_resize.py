"""예제 02: 이미지의 가로·세로 크기 변경하기.

핵심 함수: cv2.resize()
"""
from pathlib import Path
import cv2

image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# resize(원본 이미지, (새 가로 크기, 새 세로 크기))
# OpenCV에서 크기 순서는 (width, height)임.
# 이미지의 shape 순서인 (height, width)와 반대이므로 주의!
# small = cv2.resize(image, (400, 250))

print(f"변경 전: {image.shape[1]} x {image.shape[0]}")
print(f"변경 후: {small.shape[1]} x {small.shape[0]}")

# 원본과 크기를 변경한 이미지를 각각 별도 창으로 표시.
cv2.imshow("Original", image)
cv2.imshow("Resized - 400 x 250", small)
cv2.waitKey(0)
cv2.destroyAllWindows()
