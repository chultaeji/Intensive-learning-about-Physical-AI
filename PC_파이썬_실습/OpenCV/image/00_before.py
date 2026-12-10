# 00_before.py
from pathlib import Path

# 이중 밑줄, '__'을 Double Underscore 또는 "던더(Dunder)"이라고 부름
# 이름이 던더('__')로 시작하고 던더('__')로 끝나는 변수를 "특수 변수(Special Variable)"
# 또는 "특수 속성(Special Attribute)"라고 부름
print("1", __name__)            # 이 파일이 모듈로 사용될 경우 __name__의 값은 해당 모듈의 (파일)이름이고
                                # Python 인터프리터가 이 파일을 직접 실행하면 __name__의 값은 '__main__'임

print("2", __file__)            # __file__ 특수 속성은 현재 Python 코드가 저장된 "경로(문자열) 정보"를 저장하고 있음
print("3", type(__file__))      # 여기서 "경로 정보"는 "경로/파일" 형태로 파일의 이름까지도 포함하고 있음

print("4", Path.cwd())          # Path.cwd() 함수는 현재 작업 디렉토리의 경대 경로를 반환함

print("5", Path(__file__))      # 경로 문자열을 파일이나 디렉토리 경고를 다루기 편한 Path 객체로 변환
print("6", type(Path(__file__)))    

                                                # Path(__file__).resolve()는 경로를 절대 경로로 변환
                                                # 여기서 디렉토리뿐만 아니라 파일 이름까지 포함
print("7", Path(__file__).resolve().parent)     # 마지막 구성요소를 제외한 상위 경로를 추출
                                                
print("8", Path(__file__).resolve().parent / "opencv_sample.jpg")

# __file__은 현재 실행 중인 Python 파일의 위치를 뜻함.
# 따라서 VS Code를 어느 폴더에서 실행해도 같은 폴더의 사진을 찾을 수 있음.
# image_path = Path(__file__).resolve().parent / "opencv_sample.jpg"