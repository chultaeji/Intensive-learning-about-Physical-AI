"""경희대학교 Physical AI 4회차: 최종 2초 동작 분류 모델 학습.

디렉터리 구성:
  ~/workspace/Random_forest/
  ├── data_collection.py
  ├── feature_extract.py       # 기존 특징 계산 함수를 그대로 사용
  ├── final_model_train.py     # 이 파일
  ├── realtime_inference.py    # 실시간 센서 입력과 슬라이딩 윈도우
  ├── ria_mpu6050_6500.py     # 기존 MPU6050/6500 센서 모듈
  ├── motion_data/{stationary,linear,circular}/*.csv
  ├── features/features_2s.csv
  └── models/{final_dt_2s,final_rf_2s}.joblib

입력: 운동 상태별 원본 CSV 30개씩(각 200행, 4초분).
      feature_extract.create_datasets()가 각 파일을 2초씩 분할하여
      총 180개의 특징 샘플(특징 15개)을 만듭니다.

모델 설정: 이전 5-Fold 비교 실험(compare_window_sizes.py)과 동일.
      DT: max_depth=3, min_samples_leaf=2
      RF: n_estimators=100, max_depth=5, min_samples_leaf=2

이 프로그램은 앞서 모델 선택을 위한 교차검증을 끝냈다는 전제하에
모든 180개 샘플로 배포용 모델을 학습합니다.
여기서 출력되는 '학습 데이터 정확도'는 독립 평가 정확도가 아닙니다.

실행: cd ~/workspace/Random_forest && python3 final_model_train.py
필요: numpy, scikit-learn, joblib, 기존 feature_extract.py
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier

from feature_extract import FEATURE_COLUMNS, create_datasets

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"
MODEL_DIR = ROOT / "models"
LABELS = ("stationary", "linear", "circular")
SEED = 42


def load_training_data(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """2초 특징 CSV를 읽고 샘플 수와 특징 순서를 검사합니다."""
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = set(FEATURE_COLUMNS) | {"label", "source_file", "segment"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("features_2s.csv에 필요한 열이 없습니다. feature_extract.py를 확인하세요.")
        rows = list(reader)

    counts = Counter(row["label"] for row in rows)
    if len(rows) != 180 or any(counts[label] != 60 for label in LABELS):
        raise ValueError(
            f"2초 특징은 총 180개(상태별 60개)여야 합니다. "
            f"현재 총 {len(rows)}개, 클래스별 {dict(counts)}"
        )

    # 한 측정 파일에서 2초 샘플 두 개가 생성됐는지 확인합니다.
    groups = defaultdict(set)
    for row in rows:
        if row["label"] not in LABELS:
            raise ValueError(f"알 수 없는 레이블: {row['label']}")
        groups[(row["label"], row["source_file"])].add(str(row["segment"]))
    if len(groups) != 90 or any(segments != {"1", "2"} for segments in groups.values()):
        raise ValueError("원본 CSV 90개(상태별 30개), 파일마다 segment=1·2인지 확인하세요.")

    X = np.asarray([[float(row[name]) for name in FEATURE_COLUMNS] for row in rows], dtype=float)
    if not np.isfinite(X).all():
        raise ValueError("특징 데이터에 NaN 또는 무한대가 있습니다.")
    y = np.asarray([row["label"] for row in rows])
    return X, y


def save_model(model, name: str, filename: str, X: np.ndarray, y: np.ndarray) -> None:
    """모델과 입력 데이터 명세를 한 파일에 묶어 저장합니다."""
    model.fit(X, y)
    bundle = {
        "estimator": model,
        "model_name": name,
        "feature_columns": list(FEATURE_COLUMNS),
        "sample_rate_hz": 50,
        "window_samples": 100,       # 2초 x 50Hz
        "hop_samples": 50,           # 1초마다 추론
        "labels": list(LABELS),
        "training_windows": len(y),
        "training_files": 90,
    }
    output = MODEL_DIR / filename
    joblib.dump(bundle, output)
    # 이것은 훈련에 사용한 데이터의 정확도이며 모델의 일반화 성능 지표가 아닙니다.
    train_acc = np.mean(model.predict(X) == y)
    print(f"  {name:14s} → {output.relative_to(ROOT)}")
    print(f"    학습 데이터 정확도: {train_acc:.2%} (독립 검증 아님)")


def main() -> None:
    print("[1/3] 원본 데이터에서 2초 단위 특징 추출")
    create_datasets(DATA_DIR, FEATURE_DIR)

    print("\n[2/3] 학습 데이터 검증")
    X, y = load_training_data(FEATURE_DIR / "features_2s.csv")
    print(f"  입력 행렬: {X.shape[0]}행 x {X.shape[1]}특징")
    print("  상태별 샘플:", dict(Counter(y)))

    print("\n[3/3] 모든 2초 특징 데이터로 최종 모델 학습 및 저장")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    dt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=2, random_state=SEED)
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=5, min_samples_leaf=2,
        random_state=SEED, n_jobs=-1,
    )
    save_model(dt, "Decision Tree", "final_dt_2s.joblib", X, y)
    save_model(rf, "Random Forest", "final_rf_2s.joblib", X, y)
    print("\n완료! 실시간 프로그램: python3 realtime_inference.py --model dt")
    print("또는 Random Forest: python3 realtime_inference.py --model rf")


if __name__ == "__main__":
    main()

