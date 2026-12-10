"""예제 03: 컬러 이미지를 흑백(회색조) 이미지로 변환하기.

핵심 함수: cv2.cvtColor()
"""
from pathlib import Path
import cv2

image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# OpenCV에서 읽은 컬러 이미지는 기본적으로 BGR 순서임.
# COLOR_BGR2GRAY는 BGR 컬러 이미지를 한 채널의 회색조 이미지로 변환.
# gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# 컬러는 (세로, 가로, 3), 회색조는 (세로, 가로) 형태.
print(f"컬러 이미지 shape: {image.shape}")
print(f"회색조 이미지 shape: {gray.shape}")

# '흑백'이라고 표현하지만 실제로는 0~255의 밝기 단계로 표현됨.
cv2.imshow("Color - BGR", image)
cv2.imshow("Gray - 1 channel", gray)
cv2.waitKey(0)
cv2.destroyAllWindows()
