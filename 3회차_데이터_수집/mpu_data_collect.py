
"""MPU6050/MPU6500 센서 데이터를 50Hz로 수집하여 CSV 파일로 저장

필요 파일: ria_mpu6050_6500.py
필요 패키지: python3-smbus2
"""

import csv
import time
from ria_mpu6050_6500 import MPU6050_6500

# --------------------------------------------------
# 1. 데이터 수집 조건 설정
# --------------------------------------------------

SAMPLE_RATE = 10       # 샘플링 주파수: 1초에 N번 측정
DURATION = 10          # 데이터 수집 시간: 10초

# 전체 샘플 수: 50Hz × 10초 = 500개
SAMPLE_COUNT = SAMPLE_RATE * DURATION

# 샘플 간격: 1 / 50 = 0.02초(20ms)
INTERVAL = 1.0 / SAMPLE_RATE

# 수집한 데이터를 저장할 CSV 파일 이름
OUTPUT_FILE = "mpu_still_10Hz.csv"

# MPU6050 또는 MPU6500 센서 객체 생성
sensor = MPU6050_6500()

try:
    # --------------------------------------------------
    # 2. 데이터 수집 조건 출력
    # --------------------------------------------------

    print("MPU6050/6500 데이터 수집")
    print(f"샘플링 주파수 : {SAMPLE_RATE} Hz")
    print(f"수집 시간     : {DURATION}초")
    print(f"목표 샘플 수  : {SAMPLE_COUNT}개")
    print("\n데이터 수집 중...")

    # --------------------------------------------------
    # 3. CSV 파일 생성 및 데이터 수집
    # --------------------------------------------------

    # "w": 쓰기 모드 (같은 이름의 파일이 있으면 덮어씀)
    # newline="": CSV 저장 시 불필요한 빈 줄 방지
    with open(OUTPUT_FILE, "w", newline="") as file:

        # CSV 파일에 데이터를 기록할 객체 생성
        writer = csv.writer(file)

        # CSV 파일의 첫 번째 행에 열 이름 기록
        writer.writerow(["time", "ax", "ay", "az",
                         "gx", "gy", "gz"])

        # 데이터 수집 시작 시각 기록
        # perf_counter(): 경과 시간 측정에 적합한 타이머
        start = time.perf_counter()

        # 설정한 샘플 수(500개)만큼 반복
        for i in range(SAMPLE_COUNT):

            # 현재 샘플을 측정해야 할 목표 시각 계산
            target = start + i * INTERVAL

            # 목표 시각까지 남은 시간 계산
            delay = target - time.perf_counter()

            # 목표 시각보다 이르면 잠시 대기
            if delay > 0:
                time.sleep(delay)

            # 수집 시작 후 현재까지의 경과 시간
            sample_time = time.perf_counter() - start

            # 센서에서 3축 가속도와 3축 각속도 읽기
            # ax, ay, az: 가속도(g)
            # gx, gy, gz: 각속도(deg/s)
            ax, ay, az, gx, gy, gz = sensor.read_all()

            # 측정 시각과 센서 데이터를 CSV 파일에 저장
            writer.writerow([
                round(sample_time, 4),
                ax, ay, az, gx, gy, gz
            ])

            # 진행 상황 표시를 위한 경과 시간 계산
            elapsed = time.perf_counter() - start

            # 남은 시간 계산 (음수가 되지 않도록 처리)
            remaining = max(0.0, DURATION - elapsed)

            # 진행 상황을 터미널의 같은 줄에 표시
            # \r: 현재 줄의 처음으로 이동
            # end="": 출력 후 줄바꿈하지 않음
            # flush=True: 출력 내용을 즉시 표시
            print(
                f"\r경과: {elapsed:4.1f}초 / {DURATION}초 | "
                f"남은 시간: {remaining:4.1f}초 | "
                f"{i + 1:3d}/{SAMPLE_COUNT}개",
                end="", flush=True,
            )

        # --------------------------------------------------
        # 4. 설정한 전체 수집 시간까지 대기
        # --------------------------------------------------

        # 50Hz에서 마지막(500번째) 샘플의 목표 시각은
        # 수집 시작 후 9.98초임
        # 남은 시간을 기다려 전체 수집 시간을 10초로 맞춤
        remaining_wait = (
            start + DURATION
        ) - time.perf_counter()

        if remaining_wait > 0:
            time.sleep(remaining_wait)

        # 전체 소요 시간 계산
        total_elapsed = time.perf_counter() - start

    # --------------------------------------------------
    # 5. 데이터 수집 완료 메시지 출력
    # --------------------------------------------------

    print(
        f"\r경과: {total_elapsed:4.1f}초 / {DURATION}초 | "
        f"남은 시간:  0.0초 | "
        f"{SAMPLE_COUNT:3d}/{SAMPLE_COUNT}개"
    )

    print(f"데이터 수집 완료: {OUTPUT_FILE}")
    print(f"실제 소요 시간: {total_elapsed:.2f}초")

finally:
    # 정상 종료 또는 오류 발생 시 센서 통신 자원 정리
    sensor.close()
