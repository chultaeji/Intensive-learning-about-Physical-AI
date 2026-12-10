"""예제 07: 배운 기능을 조합하여 분석 결과 이미지를 만들어 저장하기.

복습 함수: imread(), resize(), rectangle(), putText(), imwrite(), imshow()
실제 AI 얼굴 검출은 아니며, 지정한 위치에 예시 박스를 그리는 실습임.
"""

# 07_final_combine.py
from pathlib import Path
import cv2

folder = Path(__file__).resolve().parent
image_path = folder / "opencv_sample.jpg"

# 1. 이미지 파일 읽기 (01번 예제 복습)
image = cv2.imread(str(image_path))
if image is None:
    raise FileNotFoundError(f"이미지 파일을 확인하세요: {image_path}")

# 2. 분석용 화면 크기로 줄이기 (02번 예제 복습)
result = cv2.resize(image, (640, 400))

# 3. 물체가 있다고 가정한 위치에 빨간 사각형 그리기 (05번 예제 복습)
#    주의: 여기서는 검출 모델을 실행하지 않음. 좌표는 미리 지정한 예시임.
cv2.rectangle(result, (190, 120), (450, 330), (0, 0, 255), 3)

# 4. 사각형 위에 결과 이름 표시하기 (06번 예제 복습)
cv2.putText(
    result, "TARGET", (190, 110),
    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2
)

# 5. 완성된 이미지를 새 파일로 저장하기 (04번 예제 복습)
output_path = folder / "07_result.png"
if not cv2.imwrite(str(output_path), result):
    raise OSError(f"파일 저장 실패: {output_path}")
print(f"결과 저장: {output_path}")

# 6. 결과를 화면에 보여주기
cv2.imshow("07 - Combined Result", result)
cv2.waitKey(0)
cv2.destroyAllWindows()
