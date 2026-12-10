"""경희대학교 Physical AI 4회차: MPU6050 실시간 동작 분류 시스템.

동작 흐름:
    MPU6050 50Hz 측정 → 최근 2초(100개) 슬라이딩 윈도우
    → 1초(50개)마다 기존 특징 15개 추출 → DT/RF 추론
    → 같은 예측이 2회 연속 나오면 최종 상태 확정.

초기 1초를 버리는 동작은 하지 않습니다. 센서 데이터를 계속 수집하고,
최초 100개가 모이면 1차 추론을 시작합니다. 이후 50개마다 추론합니다.
첫 상태 확정은 이상적으로 실행 3초 시점에 이루어집니다.

입력 및 파일 위치 (~/workspace/Random_forest 기준):
    feature_extract.py              기존 calculate_features 재사용
    ria_mpu6050_6500.py             기존 MPU6050 센서 모듈
    models/final_dt_2s.joblib        최종 Decision Tree 모델
    models/final_rf_2s.joblib        최종 Random Forest 모델

실제 센서 추론:
    python3 realtime_inference.py --model dt
    python3 realtime_inference.py --model rf
    Ctrl+C: 안전하게 수집 중단하고 센서 종료

파일 재생 테스트 (센서 없이 연산/추론 경로 시험):
    python3 realtime_inference.py --model dt --replay motion_data/linear/linear_001.csv
    이 기능은 저장된 CSV를 빠르게 재생할 뿐 '실시간 센서' 테스트가 아닙니다.

주의: 2초 윈도우가 겹치므로 연속 예측 2회는 독립된 검증이 아닙니다.
동작 전환 구간에는 두 운동이 혼합되어 판단 지연이나 오분류가 발생할 수 있습니다.
"""

from __future__ import annotations

import argparse
import csv
import time
from collections import deque
from pathlib import Path

import joblib
import numpy as np

from feature_extract import FEATURE_COLUMNS, calculate_features

ROOT = Path(__file__).resolve().parent
MODEL_PATHS = {
    "dt": ROOT / "models" / "final_dt_2s.joblib",
    "rf": ROOT / "models" / "final_rf_2s.joblib",
}
KOREAN = {
    "stationary": "정지",
    "linear": "직선 왕복",
    "circular": "원 운동",
}
RATE = 50
WINDOW = 100
HOP = 50
CONFIRM = 2


def load_model(choice: str):
    """학습 모델을 읽고 입력 특징·윈도우 설정 일치 여부를 확인합니다."""
    path = MODEL_PATHS[choice]
    if not path.is_file():
        raise FileNotFoundError(
            f"학습 모델 파일이 없습니다: {path}\n"
            "먼저 python3 final_model_train.py 를 실행하세요."
        )
    bundle = joblib.load(path)
    if not isinstance(bundle, dict):
        raise ValueError("모델 저장 형식이 다릅니다. final_model_train.py로 새로 학습하세요.")
    required = ("estimator", "feature_columns", "sample_rate_hz", "window_samples", "hop_samples")
    if any(key not in bundle for key in required):
        raise ValueError("모델 메타데이터가 누락됐습니다. 최종 학습 프로그램을 다시 실행하세요.")
    if (list(bundle["feature_columns"]) != list(FEATURE_COLUMNS)
            or bundle["sample_rate_hz"] != RATE
            or bundle["window_samples"] != WINDOW
            or bundle["hop_samples"] != HOP):
        raise ValueError("모델의 특징 순서·샘플링·윈도우 설정이 실시간 프로그램과 다릅니다.")
    return bundle["estimator"]


class SlidingClassifier:
    """입력 1개씩 누적, 최근 100개 기반으로 50개마다 예측합니다."""

    def __init__(self, estimator):
        self.estimator = estimator
        self.buffer = deque(maxlen=WINDOW)
        self.count = 0
        self.previous_prediction = None
        self.streak = 0
        self.confirmed = None

    def add_sample(self, seconds: float, values) -> dict | None:
        if len(values) != 6:
            raise ValueError("MPU6050 측정값은 (ax, ay, az, gx, gy, gz) 6개여야 합니다.")
        self.buffer.append([float(seconds), *(float(x) for x in values)])
        self.count += 1
        if self.count < WINDOW or (self.count - WINDOW) % HOP != 0:
            return None

        data = np.asarray(self.buffer, dtype=float)  # 100행 x 7열, time + 6축
        features = calculate_features(data)           # 학습 때와 동일한 함수
        X = np.asarray([[features[name] for name in FEATURE_COLUMNS]], dtype=float)
        prediction = str(self.estimator.predict(X)[0])
        if prediction not in KOREAN:
            raise ValueError(f"모델에서 알 수 없는 레이블이 반환됐습니다: {prediction}")

        if prediction == self.previous_prediction:
            self.streak += 1
        else:
            self.previous_prediction = prediction
            self.streak = 1

        changed = False
        if self.streak >= CONFIRM and prediction != self.confirmed:
            self.confirmed = prediction
            changed = True

        return {
            "time": float(seconds),
            "prediction": prediction,
            "streak": self.streak,
            "confirmed": self.confirmed,
            "changed": changed,
            "window_s": float(data[-1, 0] - data[0, 0]),
        }


def show_result(result: dict) -> None:
    guess = KOREAN[result["prediction"]]
    stable = KOREAN[result["confirmed"]] if result["confirmed"] else "판정 대기"
    run = min(result["streak"], CONFIRM)
    print(f"[{result['time']:6.2f}초] 현재 예측={guess:7s} ({run}/{CONFIRM})"
          f" | 확정 상태={stable}")
    if result["changed"]:
        print(f"    >>> 최종 상태 변경: {stable}")
    if not (1.85 <= result["window_s"] <= 2.15):
        print(f"    [주의] 최근 100개 데이터가 {result['window_s']:.2f}초에 수집됐습니다."
              " 50Hz 간격을 확인하세요.")


def run_live(classifier: SlidingClassifier) -> None:
    # 하드웨어가 없는 PC에서는 파일 재생 모드만 사용 가능하도록 지연 import.
    from ria_mpu6050_6500 import MPU6050_6500

    sensor = MPU6050_6500()
    print("실시간 센서 수집 시작 (50Hz, Ctrl+C 종료)")
    print("2초 후 첫 예측, 같은 예측 2회 연속 시 상태 확정")
    start = time.perf_counter()
    i = 0
    try:
        while True:
            # 지정된 측정 시각까지 기다리고 1회 읽기.
            scheduled = start + i / RATE
            delay = scheduled - time.perf_counter()
            if delay > 0:
                time.sleep(delay)

            stamp = time.perf_counter() - start
            values = sensor.read_all()
            outcome = classifier.add_sample(stamp, values)
            if outcome is not None:
                show_result(outcome)
            i += 1
    finally:
        sensor.close()
        print("센서 연결 종료")


def run_replay(classifier: SlidingClassifier, path: Path) -> None:
    """기존 원시 CSV를 50Hz로 수집했다고 가정하여 순서대로 입력합니다."""
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        needed = ("time", "ax", "ay", "az", "gx", "gy", "gz")
        if reader.fieldnames is None or not set(needed).issubset(reader.fieldnames):
            raise ValueError("재생 CSV 열은 time,ax,ay,az,gx,gy,gz 이어야 합니다.")
        rows = list(reader)
    if len(rows) < WINDOW:
        raise ValueError(f"재생 CSV 데이터는 최소 100행이어야 합니다. 현재 {len(rows)}행")

    print(f"파일 재생: {path} / {len(rows)}개 측정값")
    for i, row in enumerate(rows):
        # CSV의 최초 타임스탬프는 센서 취득 구현에 따라 0보다 조금 클 수 있어
        # 50Hz 샘플 인덱스를 기준으로 상대시각을 표시합니다.
        sample_time = (i + 1) / RATE
        outcome = classifier.add_sample(sample_time, [float(row[key]) for key in ("ax", "ay", "az", "gx", "gy", "gz")])
        if outcome is not None:
            show_result(outcome)
    print("파일 재생 완료 (실시간 하드웨어 성능을 검증한 것은 아닙니다)")


def main() -> None:
    parser = argparse.ArgumentParser(description="MPU6050 실시간 동작 분류 (2초/1초/연속2회)")
    parser.add_argument("--model", choices=("dt", "rf"), default="dt",
                        help="분류 모델 선택: dt(기본) 또는 rf")
    parser.add_argument("--replay", type=Path, default=None,
                        help="센서 대신 기존 CSV로 추론 과정 확인 (선택사항)")
    args = parser.parse_args()
    estimator = load_model(args.model)
    print(f"모델 선택: {args.model.upper()} | 특징 {len(FEATURE_COLUMNS)}개")
    classifier = SlidingClassifier(estimator)
    try:
        if args.replay is not None:
            run_replay(classifier, args.replay)
        else:
            run_live(classifier)
    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")


if __name__ == "__main__":
    main()

