# 예제 3. 가상 센서 데이터로 출력 화면 만들기
# 목적: f-string을 반복문, 센서 값 표시, 파일 이름 생성에 적용합니다.
# 실행: python 03_fstring_sensor_practice.py
# 실제 센서나 ria_mpu6050_6500 모듈 없이 PC에서도 실행됩니다.

# 1. 가상 측정값 준비
# 실제 센서 측정값이 아닙니다. 형식 연습용으로 작성한 숫자입니다.
# 한 묶음의 순서: ax, ay, az, gx, gy, gz
# 가속도 단위는 g, 각속도 단위는 deg/s(°/s)로 가정합니다.
samples = [
    (0.01234, -0.02345, 1.00123, 0.12, -0.34, 0.56),
    (-0.14567, 0.25678, 0.98765, -12.34, 5.67, 0.89),
    (1.23456, -1.34567, 0.87654, 123.45, -67.89, 8.90),
]

sensor_name = "MPU6050/6500"
sample_count = len(samples)  # len()은 준비된 측정값 묶음의 개수를 구합니다.

print(f"센서: {sensor_name}")
print(f"가상 측정 데이터: {sample_count}개")
print("=" * 54)

# 2. 각 묶음의 값을 꺼내 센서 실습과 같은 형식으로 출력
number = 1

for sample in samples:
    # 실제 센서 코드에서는 아래 문장 대신 sensor.read_all()을 사용합니다.
    ax, ay, az, gx, gy, gz = sample

    print(f"측정 {number:02d}/{sample_count:02d}")
    print(f"Accel(g) X={ax:7.3f} Y={ay:7.3f} Z={az:7.3f}")
    print(f"Gyro(deg/s) X={gx:7.2f} Y={gy:7.2f} Z={gz:7.2f}")

    # 3. f-string은 print문 밖에서도 문자열을 만들 때 사용할 수 있습니다.
    filename = f"sensor_{number:02d}.csv"
    print(f"저장 파일 이름 예시: {filename}")
    # 이 예제는 이름을 만들어 출력할 뿐, CSV 파일을 실제로 저장하지 않습니다.

    print("-" * 54)
    number += 1  # 다음 측정 번호로 증가

print(f"총 {sample_count}개 데이터의 출력 연습을 마쳤습니다.")

# 직접 해 보기
# 1) 가속도 출력의 7.3f를 +8.3f로 바꿔 부호 표시를 비교하세요.
# 2) 각속도 출력의 7.2f를 9.3f로 바꿔 보세요.
# 3) samples에 가상 측정값 한 묶음을 추가하고 개수와 번호를 확인하세요.
# 4) filename을 motion_001.csv처럼 세 자리 번호가 되도록 바꿔 보세요.


