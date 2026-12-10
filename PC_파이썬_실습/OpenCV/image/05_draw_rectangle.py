"""예제 05: 이미지 위에 사각형 그리기.

핵심 함수: cv2.rectangle()
"""
from pathlib import Path
import cv2

image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# copy(): 원본은 그대로 두고 그림을 그릴 복사본을 만듦.
result = image.copy()

# rectangle(이미지, 왼쪽 위 좌표, 오른쪽 아래 좌표, 색상, 두께)
# 좌표는 (x, y) = (왼쪽에서 떨어진 거리, 위에서 떨어진 거리)
# 색상은 RGB가 아니라 BGR! (0, 0, 255)는 빨간색.
# 마지막 인수 3은 사각형 테두리의 두께(픽셀)임.
# cv2.rectangle(result, (240, 150), (560, 415), (0, 0, 255), 3)

cv2.imshow("Original", image)
cv2.imshow("Rectangle", result)
cv2.waitKey(0)
cv2.destroyAllWindows()
