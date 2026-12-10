
"""경희대학교 Physical AI 6회차 - 최종 Random Forest 모델 학습.

작업 폴더:
    ~/workspace/6.Project/A_RPi/

입력:
    motion_data/
        stationary/
        normal_vibration/
        linear/
        circular/

    클래스별 CSV 30개, 총 120개
    각 CSV는 50Hz, 200행 (4초)

학습:
    원본 CSV 1개 -> 2초 특징 샘플 2개
    총 240개 특징 샘플
    특징 15개
    Random Forest (100개 트리)

출력:
    features/features_4s.csv
    features/features_2s.csv
    features/feature_summary.csv
    models/random_forest_15features_2s.joblib

주의:
    5-Fold 교차검증은 cross_validate.py에서 수행했습니다.
    이 프로그램은 전체 데이터를 사용해 최종 모델을 학습합니다.
    학습 데이터에 대한 정확도를 독립 평가 성능으로 해석하지 않습니다.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from feature_extract import (
    FEATURE_COLUMNS,
    LABELS,
    create_datasets,
)


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"
MODEL_DIR = ROOT / "models"

WINDOW_SEC = 2
EXPECTED_PER_CLASS = 30
FEATURES = tuple(FEATURE_COLUMNS)

MODEL_NAME = "random_forest_15features_2s.joblib"

# 설비 정상 및 비정상 상태 구분
NORMAL_LABELS = (
    "stationary",
    "normal_vibration",
)

ABNORMAL_LABELS = (
    "linear",
    "circular",
)


def load_training_data():
    """2초 특징 CSV를 읽고 데이터 구성을 검증합니다."""

    path = FEATURE_DIR / "features_2s.csv"

    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        reader = csv.DictReader(f)

        required = {
            "label", "source_file", "segment",
            *FEATURES,
        }

        if (
            reader.fieldnames is None
            or not required.issubset(reader.fieldnames)
        ):
            raise ValueError(
                "특징 CSV에 필요한 열이 없습니다."
            )

        rows = list(reader)

    expected_total = (
        len(LABELS) * EXPECTED_PER_CLASS * 2
    )

    if len(rows) != expected_total:
        raise ValueError(
            f"특징 샘플은 {expected_total}개여야 합니다. "
            f"현재 {len(rows)}개입니다."
        )

    counts = Counter(row["label"] for row in rows)
    groups = defaultdict(list)

    for row in rows:
        label = row["label"]
        filename = row["source_file"]

        if label not in LABELS:
            raise ValueError(
                f"알 수 없는 클래스: {label}"
            )

        groups[(label, filename)].append(
            int(row["segment"])
        )

    # 클래스별 60개 특징 샘플 확인
    for label in LABELS:
        expected_count = EXPECTED_PER_CLASS * 2

        if counts[label] != expected_count:
            raise ValueError(
                f"{label}: {expected_count}개가 필요하지만 "
                f"{counts[label]}개입니다."
            )

        expected_files = {
            f"{label}_{n:03d}.csv"
            for n in range(1, EXPECTED_PER_CLASS + 1)
        }

        actual_files = {
            filename
            for group_label, filename in groups
            if group_label == label
        }

        if actual_files != expected_files:
            raise ValueError(
                f"{label}: 원본 CSV 목록이 올바르지 않습니다.\n"
                f"누락: {sorted(expected_files - actual_files)}\n"
                f"예상 외: {sorted(actual_files - expected_files)}"
            )

    # 하나의 원본 CSV에서 2개 구간이 생성되었는지 검사
    for key, segments in groups.items():
        if sorted(segments) != [1, 2]:
            raise ValueError(
                f"{key}: 구간 번호 이상 {segments}"
            )

    X = np.asarray(
        [
            [float(row[col]) for col in FEATURES]
            for row in rows
        ],
        dtype=float,
    )

    y = np.asarray(
        [row["label"] for row in rows]
    )

    if X.shape != (expected_total, 15):
        raise ValueError(
            f"특징 행렬 크기 이상: {X.shape}"
        )

    if not np.isfinite(X).all():
        raise ValueError(
            "특징 데이터에 NaN 또는 무한대가 있습니다."
        )

    return X, y


def main():
    print("=" * 55)
    print("Physical AI 6회차 - 설비 상태 분류 모델 학습")
    print("=" * 55)

    # 1. 원시 CSV에서 최신 특징 데이터 생성
    print("\n[1] 특징 데이터 생성")

    create_datasets(DATA_DIR, FEATURE_DIR)

    # 2. 학습 데이터 읽기
    print("\n[2] 학습 데이터 확인")

    X, y = load_training_data()

    print(f"학습 샘플 수: {len(y)}개")
    print(f"특징 수: {X.shape[1]}개")
    print(f"윈도우: {WINDOW_SEC}초")

    counts = Counter(y)

    for label in LABELS:
        print(f"  {label:<18s}: {counts[label]}개")

    # 3. Random Forest 모델 생성
    print("\n[3] Random Forest 모델 생성")

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )

    # 4. 전체 데이터를 이용한 최종 모델 학습
    print("\n[4] 전체 데이터로 모델 학습")

    model.fit(X, y)

    print("모델 학습 완료")

    # 모델이 실제 학습한 클래스 확인
    if set(model.classes_) != set(LABELS):
        raise RuntimeError(
            "학습된 모델의 클래스가 예상과 다릅니다."
        )

    # 5. 모델 저장
    print("\n[5] 모델 저장")

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_path = MODEL_DIR / MODEL_NAME

    # 추론 프로그램에서 필요한 설정도 함께 저장
    model_package = {
        "model": model,
        "feature_columns": FEATURES,
        "labels": LABELS,
        "window_sec": WINDOW_SEC,
        "sample_rate": 50,
        "normal_labels": NORMAL_LABELS,
        "abnormal_labels": ABNORMAL_LABELS,
    }

    joblib.dump(
        model_package,
        model_path,
    )

    # 6. 저장 결과 확인
    print("\n[6] 저장된 모델 확인")

    loaded = joblib.load(model_path)

    if tuple(loaded["feature_columns"]) != FEATURES:
        raise RuntimeError(
            "저장된 특징 컬럼 정보가 다릅니다."
        )

    if loaded["window_sec"] != WINDOW_SEC:
        raise RuntimeError(
            "저장된 윈도우 정보가 다릅니다."
        )

    if (
        loaded["model"].n_features_in_
        != len(FEATURES)
    ):
        raise RuntimeError(
            "모델 입력 특징 수가 다릅니다."
        )

    print(f"모델 파일: {model_path}")
    print(f"특징 수: {len(FEATURES)}")
    print(f"윈도우: {WINDOW_SEC}초")
    print(f"클래스: {list(loaded['model'].classes_)}")

    print("\n" + "=" * 55)
    print("최종 Random Forest 모델 학습 및 저장 완료")
    print("=" * 55)

    print(
        "\n※ 교차검증 성능은 cross_validate.py 결과를 "
        "참고하세요."
    )
    print(
        "※ 다음 단계에서 새로운 센서 측정값으로 "
        "실시간 추론을 검증해야 합니다."
    )


if __name__ == "__main__":
    main()
