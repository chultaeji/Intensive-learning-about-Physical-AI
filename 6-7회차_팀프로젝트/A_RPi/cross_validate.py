
"""경희대학교 Physical AI 6회차 - 5-Fold 교차검증.

작업 폴더:
    ~/workspace/6.Project/A_Rpi/

입력:
    motion_data/
        stationary/
        normal_vibration/
        linear/
        circular/

    클래스별 원시 CSV 30개, 총 120개
    각 CSV는 200행 (50Hz, 4초)

비교:
    Decision Tree / Random Forest
    특징 15개 고정
    4초 윈도우 / 2초 윈도우

출력:
    features/cv_summary.csv
    features/cv_fold_scores.csv
    features/cv_predictions.csv
    features/cv_confusion_*.csv

주의:
    2초 구간의 교차검증에서는 원본 CSV 단위로
    학습과 평가 데이터를 분리합니다.

    교차검증용 모델은 저장하지 않습니다.
    최종 배포 모델은 별도로 학습해야 합니다.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier

from feature_extract import (
    FEATURE_COLUMNS,
    LABELS,
    create_datasets,
)


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"

FOLDS = 5
SEED = 42
EXPECTED_PER_CLASS = 30

WINDOWS = (4, 2)

# 6회차: 15개 특징으로 고정
FEATURES = tuple(FEATURE_COLUMNS)


def write_csv(
    path: Path,
    columns: tuple[str, ...],
    data: list[dict],
) -> None:
    """결과를 CSV 파일로 저장합니다."""
    with path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=columns,
        )
        writer.writeheader()
        writer.writerows(data)


def read_feature_rows(
    window_sec: int,
) -> list[dict[str, str]]:
    """생성된 2초 또는 4초 특징 CSV를 읽습니다."""

    path = FEATURE_DIR / f"features_{window_sec}s.csv"

    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    expected = (
        len(LABELS)
        * EXPECTED_PER_CLASS
        * (4 // window_sec)
    )

    if len(rows) != expected:
        raise ValueError(
            f"{window_sec}초 특징 샘플은 "
            f"{expected}개여야 합니다. "
            f"현재 {len(rows)}개입니다."
        )

    counts = Counter(
        row["label"] for row in rows
    )

    for label in LABELS:
        expected_count = (
            EXPECTED_PER_CLASS * (4 // window_sec)
        )

        if counts[label] != expected_count:
            raise ValueError(
                f"{label}: {expected_count}개가 필요하지만 "
                f"{counts[label]}개입니다."
            )

    # 원본 CSV별 구간 번호 검사
    groups = defaultdict(list)

    for row in rows:
        key = (
            row["label"],
            row["source_file"],
        )
        groups[key].append(int(row["segment"]))

    expected_segments = list(
        range(1, 4 // window_sec + 1)
    )

    for label in LABELS:
        expected_files = {
            f"{label}_{n:03d}.csv"
            for n in range(1, EXPECTED_PER_CLASS + 1)
        }

        actual_files = {
            source
            for (group_label, source) in groups
            if group_label == label
        }

        if actual_files != expected_files:
            raise ValueError(
                f"{label}: 파일 목록 이상\n"
                f"누락: {sorted(expected_files - actual_files)}\n"
                f"예상 외: {sorted(actual_files - expected_files)}"
            )

    for key, segments in groups.items():
        if sorted(segments) != expected_segments:
            raise ValueError(
                f"{key}: 구간 번호 이상 {segments}"
            )

    return rows


def load_and_validate():
    """원본 CSV로부터 특징을 생성하고 검증합니다."""

    create_datasets(DATA_DIR, FEATURE_DIR)

    rows_by_window = {}

    for window_sec in WINDOWS:
        rows_by_window[window_sec] = (
            read_feature_rows(window_sec)
        )

    source_sets = []

    for window_sec in WINDOWS:
        source_sets.append({
            (row["label"], row["source_file"])
            for row in rows_by_window[window_sec]
        })

    if source_sets[0] != source_sets[1]:
        raise ValueError(
            "2초와 4초 특징의 원본 CSV 목록이 다릅니다."
        )

    return rows_by_window


def make_estimator(name: str):
    """Decision Tree 또는 Random Forest 모델 생성."""

    if name == "decision_tree":
        return DecisionTreeClassifier(
            max_depth=3,
            min_samples_leaf=2,
            random_state=SEED,
        )

    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            min_samples_leaf=2,
            random_state=SEED,
            n_jobs=-1,
        )

    raise ValueError(f"알 수 없는 모델: {name}")


def make_source_splits(
    rows_4s: list[dict[str, str]],
):
    """원본 CSV 단위로 5-Fold를 생성합니다."""

    source_keys = [
        (row["label"], row["source_file"])
        for row in rows_4s
    ]

    if len(source_keys) != len(set(source_keys)):
        raise ValueError(
            "4초 특징에서 원본 CSV가 중복되었습니다."
        )

    y = np.asarray([
        row["label"] for row in rows_4s
    ])

    splitter = StratifiedKFold(
        n_splits=FOLDS,
        shuffle=True,
        random_state=SEED,
    )

    splits = []

    for train_idx, test_idx in splitter.split(
        np.zeros(len(y)),
        y,
    ):
        train_sources = {
            source_keys[i] for i in train_idx
        }

        test_sources = {
            source_keys[i] for i in test_idx
        }

        if train_sources & test_sources:
            raise RuntimeError(
                "학습/평가 원본이 중복되었습니다."
            )

        splits.append(
            (train_sources, test_sources)
        )

    return splits


def make_row_splits(rows, source_splits):
    """원본 파일 단위 Fold를 특징 행 인덱스로 변환."""

    keys = [
        (row["label"], row["source_file"])
        for row in rows
    ]

    result = []

    for train_sources, test_sources in source_splits:
        train_idx = np.asarray([
            i for i, key in enumerate(keys)
            if key in train_sources
        ], dtype=int)

        test_idx = np.asarray([
            i for i, key in enumerate(keys)
            if key in test_sources
        ], dtype=int)

        if len(train_idx) + len(test_idx) != len(rows):
            raise RuntimeError(
                "Fold에 누락된 샘플이 있습니다."
            )

        result.append((train_idx, test_idx))

    assessed = np.concatenate([
        test_idx for _, test_idx in result
    ])

    if sorted(assessed.tolist()) != list(range(len(rows))):
        raise RuntimeError(
            "교차검증 평가 인덱스 누락 또는 중복"
        )

    return result


def main() -> None:
    rows_by_window = load_and_validate()

    source_splits = make_source_splits(
        rows_by_window[4]
    )

    summary_rows = []
    fold_rows = []
    prediction_rows = []

    print("\n[6회차 - 5-Fold 교차검증]")
    print("동작 상태: 4개")
    print("특징: 15개 고정")
    print("원본 CSV: 120개 (클래스별 30개)")
    print("4초 특징: 120개")
    print("2초 특징: 240개")
    print("원본 CSV 단위로 Fold 분리\n")

    for window_sec in WINDOWS:
        rows = rows_by_window[window_sec]
        row_splits = make_row_splits(
            rows, source_splits
        )

        y = np.asarray([
            row["label"] for row in rows
        ])

        print("=" * 55)
        print(f"[{window_sec}초 특징 검증]")
        print(f"전체 특징 샘플: {len(rows)}개")
        print(
            f"Fold별 학습: {len(rows) * 4 // 5}개 "
            f"/ 평가: {len(rows) // 5}개"
        )
        print("=" * 55)

        for model_name in (
            "decision_tree",
            "random_forest",
        ):
            run_name = (
                f"{model_name}_15features_{window_sec}s"
            )

            X = np.asarray(
                [
                    [float(row[col]) for col in FEATURES]
                    for row in rows
                ],
                dtype=float,
            )

            if not np.isfinite(X).all():
                raise ValueError(
                    f"{run_name}: "
                    "NaN 또는 무한대가 있습니다."
                )

            oof_pred = np.empty(
                y.shape, dtype=object
            )

            accuracies = []
            balanced_scores = []

            print(f"\n[{run_name}]")

            for fold_idx, (
                train_idx, test_idx
            ) in enumerate(row_splits, 1):

                estimator = make_estimator(model_name)

                estimator.fit(
                    X[train_idx],
                    y[train_idx],
                )

                predicted = estimator.predict(
                    X[test_idx]
                )

                oof_pred[test_idx] = predicted

                acc = float(
                    accuracy_score(
                        y[test_idx], predicted
                    )
                )

                bacc = float(
                    balanced_accuracy_score(
                        y[test_idx], predicted
                    )
                )

                accuracies.append(acc)
                balanced_scores.append(bacc)

                correct = int(
                    np.sum(y[test_idx] == predicted)
                )

                fold_rows.append({
                    "model": run_name,
                    "window_s": window_sec,
                    "fold": fold_idx,
                    "train_count": len(train_idx),
                    "test_count": len(test_idx),
                    "correct": correct,
                    "accuracy": round(acc, 6),
                    "balanced_accuracy": round(bacc, 6),
                })

                for index, guess in zip(
                    test_idx, predicted
                ):
                    prediction_rows.append({
                        "model": run_name,
                        "window_s": window_sec,
                        "fold": fold_idx,
                        "source_file": (
                            rows[index]["source_file"]
                        ),
                        "segment": rows[index]["segment"],
                        "actual": y[index],
                        "predicted": guess,
                        "correct": int(y[index] == guess),
                    })

                print(
                    f"  Fold {fold_idx}: "
                    f"{correct}/{len(test_idx)} "
                    f"정답 ({acc:.1%})"
                )

            overall = float(
                accuracy_score(y, oof_pred)
            )

            cm = confusion_matrix(
                y, oof_pred, labels=LABELS
            )

            recalls = {}

            for k, label in enumerate(LABELS):
                total = cm[k].sum()
                recalls[label] = (
                    float(cm[k, k] / total)
                    if total > 0
                    else float("nan")
                )

            summary_row = {
                "model": run_name,
                "window_s": window_sec,
                "features": len(FEATURES),
                "folds": FOLDS,
                "samples": len(rows),
                "correct": int(np.sum(y == oof_pred)),
                "oof_accuracy": round(overall, 6),
                "mean_fold_accuracy": round(
                    float(np.mean(accuracies)), 6
                ),
                "std_fold_accuracy": round(
                    float(np.std(accuracies)), 6
                ),
                "min_fold_accuracy": round(
                    float(min(accuracies)), 6
                ),
                "max_fold_accuracy": round(
                    float(max(accuracies)), 6
                ),
                "mean_balanced_accuracy": round(
                    float(np.mean(balanced_scores)), 6
                ),
            }

            for label in LABELS:
                summary_row[f"recall_{label}"] = round(
                    recalls[label], 6
                )

            summary_rows.append(summary_row)

            confusion_file = (
                FEATURE_DIR
                / f"cv_confusion_{run_name}.csv"
            )

            write_csv(
                confusion_file,
                ("actual", *LABELS),
                [
                    {
                        "actual": actual,
                        **{
                            predicted_label: int(cm[k, j])
                            for j, predicted_label
                            in enumerate(LABELS)
                        },
                    }
                    for k, actual
                    in enumerate(LABELS)
                ],
            )

            print(
                f"  전체: "
                f"{int(np.sum(y == oof_pred))}"
                f"/{len(y)} 정답 "
                f"({overall:.1%})"
            )

            print("  클래스별 재현율:")
            for label in LABELS:
                print(
                    f"    {label:<18s}: "
                    f"{recalls[label]:.1%}"
                )

    summary_columns = (
        "model",
        "window_s",
        "features",
        "folds",
        "samples",
        "correct",
        "oof_accuracy",
        "mean_fold_accuracy",
        "std_fold_accuracy",
        "min_fold_accuracy",
        "max_fold_accuracy",
        "mean_balanced_accuracy",
        *(f"recall_{label}" for label in LABELS),
    )

    write_csv(
        FEATURE_DIR / "cv_summary.csv",
        summary_columns,
        summary_rows,
    )

    write_csv(
        FEATURE_DIR / "cv_fold_scores.csv",
        (
            "model",
            "window_s",
            "fold",
            "train_count",
            "test_count",
            "correct",
            "accuracy",
            "balanced_accuracy",
        ),
        fold_rows,
    )

    write_csv(
        FEATURE_DIR / "cv_predictions.csv",
        (
            "model",
            "window_s",
            "fold",
            "source_file",
            "segment",
            "actual",
            "predicted",
            "correct",
        ),
        prediction_rows,
    )

    print("\n" + "=" * 55)
    print("교차검증 완료")
    print(f"결과 위치: {FEATURE_DIR}")
    print("  cv_summary.csv")
    print("  cv_fold_scores.csv")
    print("  cv_predictions.csv")
    print("  cv_confusion_*.csv (총 4개)")
    print("=" * 55)

    print(
        "\n※ 최종 배포 모델은 별도로 학습해야 합니다."
    )
    print(
        "※ 모델 선택 후 새로운 측정 데이터로 "
        "독립 검증하는 것이 좋습니다."
    )


if __name__ == "__main__":
    main()
