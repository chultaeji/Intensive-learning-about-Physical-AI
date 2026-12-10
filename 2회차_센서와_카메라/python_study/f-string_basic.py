# 예제 1. f-string이란?
# 목적: 문자열 안에 변수의 값이나 계산 결과를 넣는 방법을 익힙니다.
# 실행: python 01_fstring_basics.py
# 외부 모듈이나 센서는 필요하지 않습니다.

# 1. 일반 문자열: 따옴표 안의 내용을 그대로 출력합니다.
name = "학생"
print("안녕하세요, name님!")

# 2. f-string: 따옴표 앞에 f를 붙이고, 값을 넣을 위치를 {}로 표시합니다.
# {name}에는 변수 name의 값인 '학생'이 들어갑니다.
print(f"안녕하세요, {name}님!")

# f가 없으면 {name}도 그대로 출력됩니다. 위 결과와 비교해 보세요.
print("안녕하세요, {name}님!")

print()

# 3. 여러 변수의 값을 한 문장에 넣을 수 있습니다.
sensor_name = "MPU6050"
axis_count = 6
print(f"{sensor_name}에서 가속도와 각속도, 총 {axis_count}개 값을 읽습니다.")

# 숫자도 문자열 안에 넣을 수 있으므로 str()로 직접 바꿀 필요가 없습니다.
temperature = 24.5
print(f"현재 온도: {temperature} °C")

print()

# 4. {} 안에는 변수뿐 아니라 계산식도 넣을 수 있습니다.
count = 5
interval = 1
print(f"촬영 횟수: {count}회")
print(f"촬영 사이 대기 시간: {interval}초")
print(f"첫 촬영부터 마지막 촬영까지의 대기 시간 합계: {(count - 1) * interval}초")
# 위 계산은 촬영·저장 자체에 걸리는 시간을 제외한 '대기 시간'입니다.

# 5. 중괄호 자체를 출력하려면 {{ 와 }} 를 사용합니다.
print(f"f-string의 기본 형태: f'값: {{변수}}'")

# 직접 해 보기
# 1) name을 자신의 이름으로 바꿔 실행하세요.
# 2) temperature를 다른 숫자로 바꿔 실행하세요.
# 3) humidity = 55.2를 만들고 '현재 습도: 55.2 %RH'를 출력하세요.


