
"""6회차 실습: MPU6050 설비 동작 데이터 수집 (4개 클래스).

1. 정지 (stationary)
2. 정상 가동 - 미소 진동 (normal_vibration)
3. 직선 왕복 운동 (linear)
4. 원 운동 (circular)

50Hz로 5초 측정하고 최초 1초를 제외한 200행을 CSV로 저장합니다.
기존 4회차 CSV 형식과 호환됩니다.

같은 폴더에 ria_mpu6050_6500.py가 있어야 합니다.
"""

import csv
import time
from pathlib import Path

from ria_mpu6050_6500 import MPU6050_6500

SAMPLE_RATE = 50
DURATION_SEC = 5
DISCARD_SEC = 1
TARGET_PER_CLASS = 30
DATA_ROOT = Path(__file__).resolve().parent / "motion_data"

# 6회차: 정상 가동(미소 진동) 클래스 추가
MOTIONS = {
    "1": ("stationary", "정지"),
    "2": ("normal_vibration", "정상 가동 (미소 진동)"),
    "3": ("linear", "직선 왕복 운동"),
    "4": ("circular", "원 운동"),
}

CSV_HEADER = ["time", "ax", "ay", "az", "gx", "gy", "gz"]


def next_filename(label):
    folder = DATA_ROOT / label
    folder.mkdir(parents=True, exist_ok=True)
    number = 1

    while (folder / f"{label}_{number:03d}.csv").exists():
        number += 1

    return folder / f"{label}_{number:03d}.csv"


def count_files(label):
    folder = DATA_ROOT / label
    if not folder.exists():
        return 0

    return sum(1 for _ in folder.glob(f"{label}_*.csv"))


def collect_one(sensor):
    """5초 측정 후 최초 1초를 제외한 200개 원시값 반환."""
    total_count = SAMPLE_RATE * DURATION_SEC
    discard_count = SAMPLE_RATE * DISCARD_SEC
    interval = 1.0 / SAMPLE_RATE
    records = []

    started = time.perf_counter()

    for i in range(total_count):
        scheduled = started + i * interval
        delay = scheduled - time.perf_counter()

        if delay > 0:
            time.sleep(delay)

        sampled_at = time.perf_counter()
        ax, ay, az, gx, gy, gz = sensor.read_all()

        if i >= discard_count:
            relative_time = round(
                sampled_at - (started + DISCARD_SEC), 4
            )
            records.append([
                relative_time, ax, ay, az, gx, gy, gz
            ])

    wait = (started + DURATION_SEC) - time.perf_counter()

    if wait > 0:
        time.sleep(wait)

    return records


def save_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        writer.writerows(records)


def print_sampling_check(records):
    if len(records) < 2:
        return

    gaps = [
        records[i + 1][0] - records[i][0]
        for i in range(len(records) - 1)
    ]

    avg_gap = sum(gaps) / len(gaps)
    max_gap = max(gaps)

    print(
        f"저장 구간 평균 샘플 간격: "
        f"{avg_gap * 1000:.1f} ms (목표 20.0 ms)"
    )
    print(
        f"저장 구간 최대 샘플 간격: "
        f"{max_gap * 1000:.1f} ms"
    )

    if max_gap > 0.04:
        print("주의: 40ms 초과 간격이 발생했습니다.")


def main():
    print("설비 동작 데이터 수집 - 4개 클래스")
    print("50Hz, 5초 측정, 최초 1초 제외")
    print("센서 결선이 흔들림에 의해 빠지지 않도록 주의하세요.")

    sensor = MPU6050_6500()

    try:
        while True:
            print("\n--- 현재 수집 현황 ---")

            for key, (label, korean) in MOTIONS.items():
                print(
                    f"{key}. {korean}: "
                    f"{count_files(label)}/{TARGET_PER_CLASS}회"
                )

            choice = input(
                "동작 선택 (1/2/3/4, 종료 q): "
            ).strip().lower()

            if choice == "q":
                break

            if choice not in MOTIONS:
                print("1, 2, 3, 4 또는 q를 입력하세요.")
                continue

            label, korean = MOTIONS[choice]
            print(f"선택: {korean}")

            print("Enter를 누른 뒤 선택한 동작을 시작하세요.")
            print("최초 1초 데이터는 저장하지 않습니다.")

            input("준비되면 Enter: ")

            print(f"측정 중... {korean}")

            try:
                records = collect_one(sensor)

            except Exception as exc:
                print(f"수집 실패: {exc} (파일 저장 안 함)")
                continue

            expected_count = (
                SAMPLE_RATE * (DURATION_SEC - DISCARD_SEC)
            )

            if len(records) != expected_count:
                print(
                    f"수집 개수 이상: {len(records)}개 "
                    "(파일 저장 안 함)"
                )
                continue

            path = next_filename(label)
            save_csv(path, records)

            print(f"저장 완료: {path} ({len(records)}행)")
            print_sampling_check(records)

    except (KeyboardInterrupt, EOFError):
        print("\n데이터 수집을 종료합니다.")

    finally:
        sensor.close()


if __name__ == "__main__":
    main()
