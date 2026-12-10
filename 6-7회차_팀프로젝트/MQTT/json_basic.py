
# JSON 데이터를 처리하기 위한 표준 라이브러리
import json

# Python 딕셔너리 생성
# key(키)와 value(값) 형태로 데이터 저장
data = {
    'state': 'Normal',
    'temperature': 26.4
}

# Python 딕셔너리를 JSON 형식의 문자열로 변환
# dumps(): Python 객체 → JSON 문자열
message = json.dumps(data)

# 변환된 JSON 문자열과 자료형 확인
print(message)
print(type(message).__name__)   # str (문자열)

# JSON 문자열을 다시 Python 딕셔너리로 변환
# loads(): JSON 문자열 → Python 객체
received = json.loads(message)

# 변환된 자료형 확인
print(type(received).__name__)  # dict (딕셔너리)

print()

# 딕셔너리의 키를 이용해 개별 데이터에 접근
print(received['state'])        # Normal
print(received['temperature'])  # 26.4




