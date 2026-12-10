# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] 진동을 네 가지 움직임으로 분류하고 정상/이상을 판단한다.
# ======================================================================
"""경희대 Physical AI: A 보드 4종 동작 실시간 분류.

50Hz 수집 → 최근 100개(2초) → 50개(1초)마다 RF 추론
→ 동일 예측 2회 연속이면 확정 → Normal / Abnormal

실시간 실행: python3 realtime_inference.py
CSV 테스트:  python3 realtime_inference.py --replay motion_data/linear/linear_001.csv
"""

import argparse
import csv
import time
from collections import deque
from pathlib import Path

import joblib
import numpy as np

from feature_extract import FEATURE_COLUMNS, calculate_features


# [설계 의도] 4초 구간이 조금 더 정확했지만(99.2%), 이상을 빨리 알아채려고
# 2초 구간(97.9%)을 썼다. 대신 같은 결과가 두 번 이어질 때만 상태를 확정해
# 한 번의 오판으로 상태가 바뀌지 않게 했다.
RATE = 50       # 초당 측정 횟수
WINDOW = 100   # 최근 2초 데이터
HOP = 50       # 1초마다 추론
CONFIRM = 2    # 같은 예측 2회 연속이면 확정

MODEL_PATH = Path(__file__).resolve().parent / "models/random_forest_15features_2s.joblib"

KOREAN = {
    "stationary": "정지",
    "normal_vibration": "정상 가동",
    "linear": "직선 왕복",
    "circular": "원 운동",
}
# 정지와 미세 진동은 정상, 큰 움직임인 직선 왕복과 원 운동은 이상으로 본다.
# 실제 설비 대신 센서를 손으로 움직여 흉내 낸 기준이다.
STATUS = {
    "stationary": "Normal",
    "normal_vibration": "Normal",
    "linear": "Abnormal",
    "circular": "Abnormal",
}


def load_model():
    """학습 모델을 읽고 핵심 설정이 맞는지 확인합니다."""
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"모델 파일이 없습니다: {MODEL_PATH}")

    bundle = joblib.load(MODEL_PATH)
    if (list(bundle["feature_columns"]) != list(FEATURE_COLUMNS)
            or bundle["sample_rate"] != RATE
            or bundle["window_sec"] * RATE != WINDOW):
        raise ValueError("학습 모델과 실시간 추론 설정이 일치하지 않습니다.")

    model = bundle["model"]
    if set(model.classes_) != set(STATUS):
        raise ValueError("학습 모델의 동작 클래스가 다릅니다.")
    return model


class SlidingClassifier:
    """100개 데이터를 유지하면서 50개마다 추론하고 상태를 확정합니다."""

    def __init__(self, model):
        self.model = model
        self.buffer = deque(maxlen=WINDOW)
        self.count = 0
        self.previous = None
        self.streak = 0
        self.confirmed = None

    def add_sample(self, seconds, values):
        if len(values) != 6:
            raise ValueError("센서 측정값은 가속도 3개 + 각속도 3개여야 합니다.")

        self.buffer.append([float(seconds), *(float(v) for v in values)])
        self.count += 1

        # 처음 100개가 모인 뒤부터 50개마다 한 번씩 추론
        if self.count < WINDOW or (self.count - WINDOW) % HOP != 0:
            return None

        data = np.asarray(self.buffer, dtype=float)
        features = calculate_features(data)
        x = np.asarray([[features[name] for name in FEATURE_COLUMNS]])
        prediction = str(self.model.predict(x)[0])
        if prediction not in STATUS:
            raise ValueError(f"알 수 없는 예측 결과: {prediction}")

        # 연속으로 같은 동작이 예측되어야 확정
        if prediction == self.previous:
            self.streak += 1
        else:
            self.previous = prediction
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
            "status": STATUS[self.confirmed] if self.confirmed else "Pending",
            "changed": changed,
            "window_s": float(data[-1, 0] - data[0, 0]),
        }


def show_result(result):
    """예측값과 확정된 설비 상태를 표시합니다."""
    prediction = KOREAN[result["prediction"]]
    confirmed = KOREAN[result["confirmed"]] if result["confirmed"] else "판정 대기"

    print(f'[{result["time"]:5.1f}초] 예측={prediction} ({min(result["streak"], CONFIRM)}/{CONFIRM})'
          f' | 확정={confirmed} | 상태={result["status"]}')
    if result["changed"]:
        print(f'  >>> 상태 변경: {confirmed} / {result["status"]}')
    if not (1.85 <= result["window_s"] <= 2.15):
        print(f'  [주의] 최근 100개 수집 시간: {result["window_s"]:.2f}초')


def run_live(classifier):
    """MPU6050/6500 센서에서 실시간으로 값을 읽습니다."""
    from ria_mpu6050_6500 import MPU6050_6500

    sensor = MPU6050_6500()
    start = time.perf_counter()
    i = 0
    print("실시간 분류 시작 (종료: Ctrl+C)")

    try:
        while True:
            wait = start + i / RATE - time.perf_counter()
            if wait > 0:
                time.sleep(wait)

            seconds = time.perf_counter() - start
            result = classifier.add_sample(seconds, sensor.read_all())
            if result is not None:
                show_result(result)
            i += 1
    finally:
        sensor.close()
        print("센서 연결 종료")


def run_replay(classifier, path):
    """CSV 파일 데이터를 재생해 추론 과정을 점검합니다."""
    columns = ("ax", "ay", "az", "gx", "gy", "gz")
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not set(columns).issubset(reader.fieldnames):
            raise ValueError("CSV에 가속도/각속도 열이 없습니다.")
        rows = list(reader)

    if len(rows) < WINDOW:
        raise ValueError(f"CSV 데이터는 최소 {WINDOW}행이 필요합니다.")

    print(f"CSV 재생: {path} ({len(rows)}개)")
    for i, row in enumerate(rows):
        values = [float(row[name]) for name in columns]
        result = classifier.add_sample((i + 1) / RATE, values)
        if result is not None:
            show_result(result)
    print("CSV 재생 완료 (실제 센서 성능 테스트는 아님)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path, help="CSV 파일 재생 테스트")
    args = parser.parse_args()

    classifier = SlidingClassifier(load_model())
    try:
        if args.replay:
            run_replay(classifier, args.replay)
        else:
            run_live(classifier)
    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")


if __name__ == "__main__":
    main()

