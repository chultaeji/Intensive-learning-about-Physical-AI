"""4회차 실습: MPU6050 동작 데이터 수집 (정지 / 직선 왕복 / 원 운동).

기존 3회차 센서 모듈 ria_mpu6050_6500.py 를 같은 폴더에 둡니다.
한 회 측정: 50Hz x 5초 = 250회 읽기 -> 앞 1초 제외 -> 200행 CSV 저장.
데이터를 나중에 4초/2초 구간으로 자유롭게 나눌 수 있도록 원시값만 저장합니다.
"""

import csv
import time
from pathlib import Path

from ria_mpu6050_6500 import MPU6050_6500

SAMPLE_RATE = 50
DURATION_SEC = 5
DISCARD_SEC = 1
TARGET_PER_CLASS = 30  # 목표값 표시용. 처음에는 각 동작 1회씩만 시험해도 됩니다.
DATA_ROOT = Path(__file__).resolve().parent / "motion_data"

MOTIONS = {
    "1": ("stationary", "정지"),
    "2": ("linear", "직선 왕복 운동"),
    "3": ("circular", "원 운동"),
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
    """5초 중 첫 1초를 버리고 4초 동안 취득한 200개의 원시값 반환."""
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
            relative_time = round(sampled_at - (started + DISCARD_SEC), 4)
            records.append([relative_time, ax, ay, az, gx, gy, gz])

    wait = (started + DURATION_SEC) - time.perf_counter()
    if wait > 0:
        time.sleep(wait)

    return records


def save_csv(path, records):
    # 200개를 수집한 후에만 파일을 생성합니다.
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_HEADER)
        writer.writerows(records)


def print_sampling_check(records):
    if len(records) < 2:
        return
    gaps = [records[i + 1][0] - records[i][0] for i in range(len(records) - 1)]
    avg_gap = sum(gaps) / len(gaps)
    max_gap = max(gaps)
    print(f"저장 구간 평균 샘플 간격: {avg_gap * 1000:.1f} ms (목표 20.0 ms)")
    print(f"저장 구간 최대 샘플 간격: {max_gap * 1000:.1f} ms")
    if max_gap > 0.04:
        print("주의: 샘플 간격이 40 ms를 초과했습니다. 수집 안정성을 확인하세요.")


def main():
    print("MPU6050 동작 데이터 수집 (50Hz, 5초 측정, 최초 1초 제외)")
    print("센서 결선에 무리가 가지 않도록 충분한 선 길이를 확보하세요.")
    sensor = MPU6050_6500()
    try:
        while True:
            print("\n--- 현재 수집 현황 ---")
            for key, (label, korean) in MOTIONS.items():
                print(f"{key}. {korean}: {count_files(label)}/{TARGET_PER_CLASS}회")
            choice = input("동작 선택 (1/2/3, 종료 q): ").strip().lower()
            if choice == "q":
                break
            if choice not in MOTIONS:
                print("1, 2, 3 또는 q를 입력하세요.")
                continue

            label, korean = MOTIONS[choice]
            print(f"선택: {korean}")
            print("Enter를 누른 뒤 동작을 시작하세요. 초기 1초 데이터는 버립니다.")
            input("준비되면 Enter: ")
            print("측정 중... 5초간 센서를 움직여 주세요.")

            try:
                records = collect_one(sensor)
            except Exception as exc:
                print(f"수집 실패: {exc} (파일 저장 안 함)")
                continue

            if len(records) != SAMPLE_RATE * (DURATION_SEC - DISCARD_SEC):
                print(f"수집 개수 이상: {len(records)}개 (파일 저장 안 함)")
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
