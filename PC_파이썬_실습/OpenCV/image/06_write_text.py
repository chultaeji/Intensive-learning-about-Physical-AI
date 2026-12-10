"""예제 06: 이미지 위에 영문 텍스트 표시하기.

핵심 함수: cv2.putText()
"""
from pathlib import Path
import cv2

image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

result = image.copy()

# putText(이미지, 텍스트, 기준점, 글꼴, 크기, 색상, 두께)
# 기준점 (250, 140)은 글자의 왼쪽 아래 기준선 부근임.
# FONT_HERSHEY_SIMPLEX: OpenCV에 기본 포함된 영문용 글꼴.
# (255, 0, 0)은 BGR에서 파란색임.
# OpenCV 기본 putText()는 한글을 정상 표시하지 못할 수 있어 영문 사용.
# cv2.putText(
#     result, "DETECTED OBJECT", (250, 140),
#     cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2
# )

cv2.imshow("Text on Image", result)
cv2.waitKey(0)
cv2.destroyAllWindows()
