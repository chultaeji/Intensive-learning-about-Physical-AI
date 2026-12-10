"""경희대학교 Physical AI 4회차 - 5-Fold 교차검증.

배치 위치:
    ~/workspace/Random_forest/cross_validate.py
    ~/workspace/Random_forest/feature_extract.py
    ~/workspace/Random_forest/motion_data/{stationary,linear,circular}/*.csv

입력: 원시 데이터 (동작별 정확히 30개 CSV, 각 200행 = 4초)
방법: 4초 CSV 파일 1개 -> 특징 샘플 1개; StratifiedKFold(5)
모델: Decision Tree / Random Forest x 특징 12개 / 15개
출력: features/cv_summary.csv         : 모델별 교차검증 요약
      features/cv_fold_scores.csv     : 5개 Fold 성능
      features/cv_predictions.csv     : 각 테스트 파일의 예측값
      features/cv_confusion_*.csv     : 누적 혼동행렬

주의: 이 프로그램은 교차검증을 수행하지만, 배포용 최종 모델을 저장하지는 않습니다.
      각 Fold마다 새로운 모델을 학습하며, 그 Fold의 평가 데이터는 학습하지 않습니다.
      같은 측정 원본에서 여러 샘플을 만들어 학습/평가에 나누어 넣지 않습니다.

실행:
    cd ~/workspace/Random_forest
    python3 cross_validate.py

의존성: numpy, scikit-learn; 동일 폴더의 feature_extract.py
"""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier

from feature_extract import FEATURE_COLUMNS, create_datasets


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"
LABELS = ("stationary", "linear", "circular")
FOLDS = 5
SEED = 42
EXPECTED_PER_CLASS = 30
FEATURE_SETS = {
    "basic12": tuple(FEATURE_COLUMNS[:12]),
    "extended15": tuple(FEATURE_COLUMNS),
}


def write_csv(path: Path, columns: tuple[str, ...], data: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(data)


def load_and_validate() -> list[dict[str, str]]:
    """원본 CSV에서 특징을 다시 만들고, 상태별 파일 30개 여부를 검사."""
    create_datasets(DATA_DIR, FEATURE_DIR)
    path = FEATURE_DIR / "features_4s.csv"
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != len(LABELS) * EXPECTED_PER_CLASS:
        raise ValueError(
            f"4초 특징 샘플은 90개여야 합니다. 현재 {len(rows)}개입니다. "
            "motion_data/ 아래 CSV 파일 개수를 확인하세요."
        )
    counts = Counter(row["label"] for row in rows)
    for label in LABELS:
        if counts[label] != EXPECTED_PER_CLASS:
            raise ValueError(f"{label}: 30개가 필요하지만 {counts[label]}개입니다.")
        actual = {row["source_file"] for row in rows if row["label"] == label}
        expected = {f"{label}_{n:03d}.csv" for n in range(1, 31)}
        if actual != expected:
            raise ValueError(
                f"{label} 파일 번호 확인: 누락={sorted(expected - actual)}, "
                f"예상 외={sorted(actual - expected)}"
            )
    source_ids = [(row["label"], row["source_file"]) for row in rows]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("4초 데이터에서 동일 측정 파일이 중복되었습니다.")
    if any(row["segment"] != "1" for row in rows):
        raise ValueError("4초 데이터에서는 각 원본당 한 개의 segment만 있어야 합니다.")
    return rows


def make_estimator(name: str):
    """이전 model_train.py의 설정과 동일하게 모델 생성."""
    if name == "decision_tree":
        return DecisionTreeClassifier(max_depth=3, min_samples_leaf=2, random_state=SEED)
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=100, max_depth=5, min_samples_leaf=2,
            random_state=SEED, n_jobs=-1,
        )
    raise ValueError(f"알 수 없는 모델: {name}")


def main() -> None:
    rows = load_and_validate()
    y = np.asarray([row["label"] for row in rows])
    splitter = StratifiedKFold(n_splits=FOLDS, shuffle=True, random_state=SEED)

    all_splits = list(splitter.split(np.zeros(len(rows)), y))
    # 모든 샘플은 정확히 한 번 평가. 각 Fold에는 클래스별 평가 데이터 6개.
    assessed = np.concatenate([test_indices for _, test_indices in all_splits])
    if sorted(assessed.tolist()) != list(range(len(rows))):
        raise RuntimeError("교차검증의 평가 인덱스에 누락이나 중복이 있습니다.")

    print("\n[5-Fold 교차검증] 전체 90개 = 정지 30 / 직선 왕복 30 / 원 운동 30")
    print("각 Fold: 학습 72개(상태별 24) / 평가 18개(상태별 6)")
    print("4초 특징 벡터 기준, 모델마다 5회씩 새로 학습합니다.\n")

    summary_rows: list[dict] = []
    fold_rows: list[dict] = []
    prediction_rows: list[dict] = []

    for model_name in ("decision_tree", "random_forest"):
        for feature_name, columns in FEATURE_SETS.items():
            run_name = f"{model_name}_{feature_name}"
            X = np.asarray(
                [[float(row[col]) for col in columns] for row in rows], dtype=float
            )
            if not np.isfinite(X).all():
                raise ValueError(f"{run_name}: 특징에 NaN 또는 무한대가 있습니다.")

            oof_pred = np.empty(y.shape, dtype=object)  # out-of-fold 예측
            accuracies = []
            balanced_scores = []
            print(f"[{run_name}]")

            for fold_idx, (train_idx, test_idx) in enumerate(all_splits, 1):
                estimator = make_estimator(model_name)  # Fold마다 처음부터 학습
                estimator.fit(X[train_idx], y[train_idx])
                predicted = estimator.predict(X[test_idx])
                oof_pred[test_idx] = predicted

                acc = float(accuracy_score(y[test_idx], predicted))
                bacc = float(balanced_accuracy_score(y[test_idx], predicted))
                accuracies.append(acc)
                balanced_scores.append(bacc)

                fold_rows.append({
                    "model": run_name,
                    "fold": fold_idx,
                    "train_count": len(train_idx),
                    "test_count": len(test_idx),
                    "correct": int(np.sum(y[test_idx] == predicted)),
                    "accuracy": round(acc, 6),
                    "balanced_accuracy": round(bacc, 6),
                })
                for index, guess in zip(test_idx, predicted):
                    prediction_rows.append({
                        "model": run_name,
                        "fold": fold_idx,
                        "source_file": rows[index]["source_file"],
                        "actual": y[index],
                        "predicted": guess,
                        "correct": int(y[index] == guess),
                    })
                print(f"  Fold {fold_idx}: {int(np.sum(y[test_idx] == predicted)):2d}/18 "
                      f"정답 ({acc:.1%})")

            overall = float(accuracy_score(y, oof_pred))
            cm = confusion_matrix(y, oof_pred, labels=LABELS)
            recalls = {
                label: (float(cm[k, k] / cm[k].sum()) if cm[k].sum() else float("nan"))
                for k, label in enumerate(LABELS)
            }
            summary_rows.append({
                "model": run_name,
                "features": len(columns),
                "folds": FOLDS,
                "samples": len(rows),
                "correct": int(np.sum(y == oof_pred)),
                "oof_accuracy": round(overall, 6),
                "mean_fold_accuracy": round(float(np.mean(accuracies)), 6),
                "std_fold_accuracy": round(float(np.std(accuracies)), 6),
                "min_fold_accuracy": round(float(min(accuracies)), 6),
                "max_fold_accuracy": round(float(max(accuracies)), 6),
                "recall_stationary": round(recalls["stationary"], 6),
                "recall_linear": round(recalls["linear"], 6),
                "recall_circular": round(recalls["circular"], 6),
            })

            write_csv(
                FEATURE_DIR / f"cv_confusion_{run_name}.csv",
                ("actual", *LABELS),
                [
                    {"actual": actual, **{
                        predicted_label: int(cm[k, j])
                        for j, predicted_label in enumerate(LABELS)
                    }}
                    for k, actual in enumerate(LABELS)
                ],
            )
            print(f"  5-Fold 전체: {int(np.sum(y == oof_pred))}/90 정답 "
                  f"({overall:.1%}), Fold 표준편차 {np.std(accuracies):.3f}")
            print(f"  상태별 재현율: 정지 {recalls['stationary']:.1%} / "
                  f"직선 왕복 {recalls['linear']:.1%} / "
                  f"원 운동 {recalls['circular']:.1%}\n")

    write_csv(
        FEATURE_DIR / "cv_summary.csv",
        ("model", "features", "folds", "samples", "correct", "oof_accuracy",
         "mean_fold_accuracy", "std_fold_accuracy", "min_fold_accuracy",
         "max_fold_accuracy", "recall_stationary", "recall_linear", "recall_circular"),
        summary_rows,
    )
    write_csv(
        FEATURE_DIR / "cv_fold_scores.csv",
        ("model", "fold", "train_count", "test_count", "correct",
         "accuracy", "balanced_accuracy"),
        fold_rows,
    )
    write_csv(
        FEATURE_DIR / "cv_predictions.csv",
        ("model", "fold", "source_file", "actual", "predicted", "correct"),
        prediction_rows,
    )
    print("결과 저장 위치: ~/workspace/Random_forest/features/")
    print("  cv_summary.csv / cv_fold_scores.csv / cv_predictions.csv")
    print("  cv_confusion_*.csv (모델별 4개)")
    print("※ 모델 선택 후 별도 데이터로 독립 검증하는 단계가 필요합니다.")


if __name__ == "__main__":
    main()

