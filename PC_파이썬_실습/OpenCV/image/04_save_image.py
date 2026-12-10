"""예제 04: 이미지를 다른 이름의 파일로 저장하기.

핵심 함수: cv2.imwrite()
"""
from pathlib import Path
import cv2

folder = Path(__file__).resolve().parent
image_path = folder / "opencv_sample.jpg"
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# imwrite(저장할 파일 경로, 이미지 데이터)
# 확장자를 .png로 지정하면 PNG 이미지 형식으로 저장됨.
# 원본 opencv_sample.jpg는 변경하거나 덮어쓰지 않음.
output_path = folder / "04_saved_image.png"
# success = cv2.imwrite(str(output_path), image)

# imwrite()는 저장 성공 시 True, 실패 시 False를 반환함.
if success:
    print(f"파일 저장 성공: {output_path}")
else:
    print("파일 저장 실패: 폴더 권한과 파일 경로를 확인하세요.")
