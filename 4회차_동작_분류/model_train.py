"""경희대학교 Physical AI 4회차 - Decision Tree / Random Forest 학습 및 비교.

최종 실습 디렉터리 구조:
    ~/workspace/Random_forest/
    ├── data_collection.py              # 센서 데이터 수집
    ├── feature_extract.py              # 4초/2초 특징 추출
    ├── model_train.py                  # 이 파일
    ├── motion_data/
    │   ├── stationary/stationary_001.csv ... stationary_010.csv
    │   ├── linear/linear_001.csv ... linear_010.csv
    │   └── circular/circular_001.csv ... circular_010.csv
    ├── features/                       # 특징 및 평가 결과
    └── models/                         # 학습된 모델

실행: cd ~/workspace/Random_forest && python3 model_train.py
의존 패키지: numpy, scikit-learn, joblib / 동일 폴더의 feature_extract.py

이 프로그램은 feature_extract.py로부터 원시 데이터를 다시 읽어 특징 CSV를
생성한 다음, 4초 단위 특징 샘플 30개를 이용해 모델 네 가지를 비교합니다.

실험: Decision Tree, Random Forest 각각 기본 특징 12개 vs 확장 특징 15개.
분리: 각 동작 상태별 10개 중 학습 7개, 테스트 3개 (총 학습 21 / 테스트 9).
      동일한 원시 CSV에서 나온 데이터가 학습/테스트에 동시에 들어가지 않습니다.
      이번 모델 학습에서는 4초짜리 원본 파일 하나 = 샘플 하나로 사용합니다.

테스트 파일(학습에 사용하지 않음):
    stationary : stationary_008.csv, 009.csv, 010.csv
    linear     : linear_005.csv, 006.csv, 010.csv
                 (005~006: 기존에 수집한 짧은 왕복 거리 3cm 이내)
    circular   : circular_008.csv, 009.csv, 010.csv
                 (009~010: 기존에 수집한 작은 원 지름 약 2cm)

출력:
    features/data_split.csv           파일별 학습/테스트 구분
    features/model_comparison.csv     모델별 정확도
    features/test_predictions.csv     테스트 파일별 실제/예측 결과
    features/confusion_*.csv          모델별 혼동행렬
    models/*.joblib                   학습된 모델 및 특징 컬럼 정보

주의: 테스트 9개만으로 구한 정확도는 예비 결과입니다. 새 측정 데이터에 대한
      일반화 성능은 추후 별도 검증이 필요합니다.
"""
from __future__ import annotations

import csv
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.tree import DecisionTreeClassifier

from feature_extract import FEATURE_COLUMNS, create_datasets


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"
MODEL_DIR = ROOT / "models"
LABELS = ("stationary", "linear", "circular")

# 파일 이름의 일련번호로 테스트 세트를 고정합니다.
# 임의 분할과 달리 사용자가 측정한 짧은 움직임 데이터를 테스트에 포함시킵니다.
TEST_FILE_NUMBERS = {
    "stationary": (8, 9, 10),
    "linear": (5, 6, 10),
    "circular": (8, 9, 10),
}
FEATURE_SETS = {
    "basic12": tuple(FEATURE_COLUMNS[:12]),
    "extended15": tuple(FEATURE_COLUMNS),
}


def validate_and_split(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """상태별 10개 측정 파일을 확인하고 학습 7개/테스트 3개로 분리합니다."""
    seen = set()
    groups = {"train": [], "test": []}

    for row in rows:
        label = row["label"]
        filename = row["source_file"]
        if label not in LABELS:
            raise ValueError(f"지원하지 않는 레이블: {label}")
        if (label, filename) in seen:
            raise ValueError(f"중복된 4초 샘플: {filename}")
        seen.add((label, filename))
        expected = {f"{label}_{i:03d}.csv" for i in range(1, 11)}
        if filename not in expected:
            raise ValueError(f"예상하지 않은 파일 이름: {filename} (001~010만 사용)")

        test_files = {f"{label}_{i:03d}.csv" for i in TEST_FILE_NUMBERS[label]}
        group = "test" if filename in test_files else "train"
        groups[group].append(row)

    for label in LABELS:
        expected = {f"{label}_{i:03d}.csv" for i in range(1, 11)}
        present = {row["source_file"] for row in rows if row["label"] == label}
        if present != expected:
            raise ValueError(f"{label}: 001~010 파일 확인 필요 / 누락={sorted(expected - present)}")
        n_train = sum(row["label"] == label for row in groups["train"])
        n_test = sum(row["label"] == label for row in groups["test"])
        if (n_train, n_test) != (7, 3):
            raise RuntimeError(f"{label} 분할 오류: 학습 {n_train}개, 테스트 {n_test}개")
    return groups


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def matrix(rows: list[dict[str, str]], features: tuple[str, ...]):
    """CSV의 특징값을 scikit-learn의 X(입력)/y(정답 레이블)로 변환합니다."""
    X = np.array([[float(row[col]) for col in features] for row in rows], dtype=float)
    y = np.array([row["label"] for row in rows])
    if not np.isfinite(X).all():
        raise ValueError("학습 특징에 NaN 또는 무한대가 포함되어 있습니다.")
    return X, y


def main() -> None:
    # 1) motion_data/ 아래 세 운동 폴더를 읽어 features/를 최신 데이터로 갱신
    create_datasets(DATA_DIR, FEATURE_DIR)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # 2) 4초 단위 특징 파일을 불러와 원본 CSV 단위로 학습/테스트 분리
    with (FEATURE_DIR / "features_4s.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    groups = validate_and_split(rows)
    train_rows, test_rows = groups["train"], groups["test"]

    write_csv(
        FEATURE_DIR / "data_split.csv",
        ("source_file", "label", "partition"),
        [
            {"source_file": row["source_file"], "label": row["label"], "partition": part}
            for part, subset in groups.items() for row in subset
        ],
    )

    # 3) Decision Tree / Random Forest × 특징 12개 / 15개 = 모델 4종 비교
    summaries = []
    predictions = []
    for feature_set_name, feature_names in FEATURE_SETS.items():
        X_train, y_train = matrix(train_rows, feature_names)
        X_test, y_test = matrix(test_rows, feature_names)
        estimators = {
            "decision_tree": DecisionTreeClassifier(
                max_depth=3, min_samples_leaf=2, random_state=42
            ),
            "random_forest": RandomForestClassifier(
                n_estimators=100, max_depth=5,
                min_samples_leaf=2, random_state=42, n_jobs=-1
            ),
        }

        for model_name, model in estimators.items():
            model.fit(X_train, y_train)
            predicted = model.predict(X_test)
            correct_count = int(np.sum(y_test == predicted))
            accuracy = float(accuracy_score(y_test, predicted))
            balanced = float(balanced_accuracy_score(y_test, predicted))
            run_name = f"{model_name}_{feature_set_name}"

            summaries.append({
                "model": model_name, "features": feature_set_name,
                "train_count": len(y_train), "test_count": len(y_test),
                "correct": correct_count, "accuracy": round(accuracy, 4),
                "balanced_accuracy": round(balanced, 4),
            })
            for row, actual, prediction in zip(test_rows, y_test, predicted):
                predictions.append({
                    "model": run_name, "source_file": row["source_file"],
                    "actual": actual, "predicted": prediction,
                    "correct": int(actual == prediction),
                })

            conf = confusion_matrix(y_test, predicted, labels=LABELS)
            write_csv(
                FEATURE_DIR / f"confusion_{run_name}.csv",
                ("actual", *LABELS),
                [
                    {"actual": actual_name, **{
                        predicted_name: int(conf[i, j])
                        for j, predicted_name in enumerate(LABELS)
                    }}
                    for i, actual_name in enumerate(LABELS)
                ],
            )

            # 모델과 특징명, 학습 구간 길이를 함께 저장하여 추론 시 재사용
            joblib.dump(
                {"model": model, "feature_columns": feature_names,
                 "labels": LABELS, "window_sec": 4},
                MODEL_DIR / f"{run_name}.joblib",
            )
            print(f"\n{run_name}: {correct_count}/9개 정답 (정확도 {accuracy:.1%})")
            print("혼동행렬: 행=실제, 열=예측 (stationary, linear, circular)")
            print(conf)

    # 4) 결과를 사람이 읽기 좋은 CSV로 보존
    write_csv(
        FEATURE_DIR / "model_comparison.csv",
        ("model", "features", "train_count", "test_count", "correct",
         "accuracy", "balanced_accuracy"),
        summaries,
    )
    write_csv(
        FEATURE_DIR / "test_predictions.csv",
        ("model", "source_file", "actual", "predicted", "correct"),
        predictions,
    )
    print("\n학습 21개(상태별 7) / 테스트 9개(상태별 3)")
    print("평가 결과: features/model_comparison.csv, features/test_predictions.csv")
    print("학습 모델: models/*.joblib")
    print("주의: 평가 데이터가 9개뿐이므로 정확도는 예비 결과입니다.")


if __name__ == "__main__":
    main()

