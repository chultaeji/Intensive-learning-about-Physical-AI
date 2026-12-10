"""예제 01: 사진 파일을 읽고 화면에 표시하기.

핵심 함수: cv2.imread(), cv2.imshow()
"""
from pathlib import Path
import cv2

# __file__은 현재 실행 중인 Python 파일의 위치를 뜻함.
# 따라서 VS Code를 어느 폴더에서 실행해도 같은 폴더의 사진을 찾을 수 있음.
image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"

# imread(): 디스크에 저장된 이미지를 메모리로 읽음.
# 결과는 숫자가 들어 있는 NumPy 배열이며, 컬러 이미지의 순서는 B, G, R임.
# image = cv2.imread(str(image_path))

# 경로가 틀렸거나 파일을 읽지 못하면 image는 None이 됨.
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# shape: (세로 높이, 가로 너비, 색상 채널 수)
height, width, channels = image.shape
print(f"가로: {width}px, 세로: {height}px, 채널: {channels}개")

# imshow(창 제목, 이미지): 새 창에 이미지를 표시함.
#cv2.imshow("01 - Original Image", image)

# waitKey(0): 아무 키나 누를 때까지 기다림. 0은 시간 제한이 없다는 뜻.
# 창이 바로 닫히지 않도록 하는 보조 함수임.
cv2.waitKey(0)
cv2.destroyAllWindows()  # 모든 OpenCV 창을 닫음.
