"""예제 01: 동영상 파일 열기

이번 예제의 핵심: cv2.VideoCapture()
영상은 사진(프레임)이 시간 순서대로 모인 데이터입니다.
"""
from pathlib import Path
import cv2

# __file__: 현재 실행 중인 Python 파일의 경로
# .parent: 현재 Python 파일이 들어 있는 폴더
# 현재 작업 폴더와 관계없이 같은 폴더의 영상 파일을 찾습니다.
BASE_DIR = Path(__file__).resolve().parent      # BASE_DIR은 문자열(str)이 아니라 Path 객체임
VIDEO_FILE = BASE_DIR / "sample_video.avi"      # pathlib.Path 클래스는 / 연산자를 경로 연결 연산자로 정의하고 있음

# 필요하면 2회차에서 촬영한 영상으로 변경하세요.
# VIDEO_FILE = BASE_DIR / "video_01.mp4"

if not VIDEO_FILE.is_file():
    raise FileNotFoundError(f"영상 파일이 없습니다: {VIDEO_FILE}")

# 핵심 함수: VideoCapture(파일 경로)
# 영상을 재생하는 것이 아니라, 프레임을 읽기 위한 객체를 만듭니다.
# cap = cv2.VideoCapture(str(VIDEO_FILE))

try:
    # isOpened(): 영상 파일을 정상적으로 열었는지 검사
    if not cap.isOpened():
        raise RuntimeError("동영상 열기에 실패했습니다. 파일 형식과 코덱을 확인하세요.")
    print("동영상 파일 열기 성공!")
    print(f"파일: {VIDEO_FILE.name}")
finally:
    # 사용이 끝난 영상 파일과 관련 자원을 반환합니다.
    cap.release()
    print("동영상 파일 닫기 완료")
