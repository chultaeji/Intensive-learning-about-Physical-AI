"""경희대학교 Physical AI 4회차: 2초 vs 4초 윈도우 5-Fold 교차검증.

실행 위치(스크립트와 feature_extract.py는 같은 디렉터리):
    ~/workspace/Random_forest/
        feature_extract.py
        compare_window_sizes.py  # 이 파일
        motion_data/stationary/stationary_001.csv ... _030.csv
        motion_data/linear/linear_001.csv ... _030.csv
        motion_data/circular/circular_001.csv ... _030.csv
        features/              # 결과 자동 생성

실행:
    python3 compare_window_sizes.py

실험 설계:
    - 50Hz, CSV 한 파일당 4초(200행) 원시 데이터.
    - 4초 방식: 파일 하나 -> 특징 벡터 1개 (총 90개).
    - 2초 방식: 파일 하나 -> 특징 벡터 2개 (총 180개).
    - 동일 원본 파일에서 나온 2초 샘플 둘은 반드시 같은 Fold에 배정.
    - 모든 모델이 동일한 원본 파일 단위 5-Fold 분할 사용.
    - DT / RF 각각 12개 특징 / 15개 특징 비교.
    - 2초는 개별 윈도우 정확도와 원본 파일 단위 평균 예측확률 정확도를 모두 기록.
      원본 파일 단위 결과는 2개 2초 구간의 예측확률을 평균한 후 최종 분류.
      이는 실시간 추론의 2회 연속 일치 조건과 다르므로 혼동하지 마세요.

출력: features/window_compare_summary.csv, window_compare_fold_scores.csv,
      window_compare_predictions.csv, window_compare_confusion_*.csv
기존 cv_summary.csv 등 기존 실험 결과는 덮어쓰지 않습니다.

의존 패키지: numpy, scikit-learn, 동일 디렉터리의 feature_extract.py
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier

from feature_extract import FEATURE_COLUMNS, create_datasets

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"
LABELS = ("stationary", "linear", "circular")
FEATURE_SETS = {
    "basic12": tuple(FEATURE_COLUMNS[:12]),
    "extended15": tuple(FEATURE_COLUMNS),
}
SEED = 42


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_csv(filename: str, columns: tuple[str, ...], data: list[dict]) -> None:
    dest = FEATURE_DIR / filename
    with dest.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(data)


def make_model(algorithm: str):
    """기존 cross_validate.py와 동일한 하이퍼파라미터."""
    if algorithm == "DT":
        return DecisionTreeClassifier(
            max_depth=3, min_samples_leaf=2, random_state=SEED
        )
    if algorithm == "RF":
        return RandomForestClassifier(
            n_estimators=100, max_depth=5,
            min_samples_leaf=2, random_state=SEED, n_jobs=-1
        )
    raise ValueError(f"지원하지 않는 모델: {algorithm}")


def file_key(row: dict[str, str]) -> tuple[str, str]:
    return row["label"], row["source_file"]


def main() -> None:
    print("[1/3] 4초·2초 특징 추출 (원시 CSV 90개)")
    create_datasets(DATA_DIR, FEATURE_DIR)
    rows4 = read_csv(FEATURE_DIR / "features_4s.csv")
    rows2 = read_csv(FEATURE_DIR / "features_2s.csv")

    file_keys = [file_key(row) for row in rows4]
    if len(file_keys) != 90 or len(set(file_keys)) != 90:
        raise ValueError("4초 방식: 중복 없는 원본 파일 90개가 필요합니다.")
    counts = Counter(label for label, _ in file_keys)
    if any(counts[label] != 30 for label in LABELS):
        raise ValueError(f"각 상태별 원본 CSV가 30개여야 합니다: {dict(counts)}")

    index2 = defaultdict(list)
    for i, row in enumerate(rows2):
        index2[file_key(row)].append(i)
    if len(rows2) != 180 or set(index2) != set(file_keys) or any(
        len(index2[key]) != 2 for key in file_keys
    ):
        raise ValueError("2초 방식: 각 원본 파일당 특징 샘플 2개가 필요합니다.")

    y_file = np.asarray([row["label"] for row in rows4])
    # 먼저 원본 파일 90개를 나눈 후, 2초 구간에도 똑같은 분할을 적용합니다.
    folds = list(StratifiedKFold(
        n_splits=5, shuffle=True, random_state=SEED
    ).split(np.zeros(len(rows4)), y_file))

    # 원본 파일 단위의 Fold가 겹치지 않는지 추가 확인.
    for train_ids, test_ids in folds:
        assert set(train_ids).isdisjoint(set(test_ids))
        assert Counter(y_file[train_ids]) == Counter({k: 24 for k in LABELS})
        assert Counter(y_file[test_ids]) == Counter({k: 6 for k in LABELS})

    summaries, fold_scores, predictions = [], [], []
    print("[2/3] 같은 원본 파일 기준 5-Fold 교차검증")

    for window, rows in ((4, rows4), (2, rows2)):
        for algorithm in ("DT", "RF"):
            for feature_name, feature_cols in FEATURE_SETS.items():
                model_name = f"{algorithm}_{feature_name}"
                X = np.asarray([[float(row[c]) for c in feature_cols] for row in rows])
                if not np.isfinite(X).all():
                    raise ValueError(f"{window}초 {model_name}: NaN 또는 Inf 발견")

                all_files_actual = []
                all_files_predicted = []
                all_win_correct = 0
                fold_acc_files = []

                for fold_id, (train_files, test_files) in enumerate(folds, start=1):
                    if window == 4:
                        train_idx = list(train_files)
                        test_idx = list(test_files)
                    else:
                        train_idx = [i for k in train_files for i in index2[file_keys[k]]]
                        test_idx = [i for k in test_files for i in index2[file_keys[k]]]
                    # Fold당 4초: 학습 72, 평가 18 / 2초: 학습 144, 평가 36
                    assert len(train_idx) == (72 if window == 4 else 144)
                    assert len(test_idx) == (18 if window == 4 else 36)

                    model = make_model(algorithm)
                    y_train = np.asarray([rows[i]["label"] for i in train_idx])
                    y_test = np.asarray([rows[i]["label"] for i in test_idx])
                    model.fit(X[train_idx], y_train)
                    win_preds = model.predict(X[test_idx])
                    win_acc = accuracy_score(y_test, win_preds)
                    all_win_correct += int(np.sum(y_test == win_preds))

                    for pos, guessed in zip(test_idx, win_preds):
                        predictions.append({
                            "window_s": window, "model": model_name, "fold": fold_id,
                            "prediction_unit": "window", "label": rows[pos]["label"],
                            "source_file": rows[pos]["source_file"],
                            "segment": rows[pos]["segment"],
                            "predicted": guessed,
                            "correct": int(rows[pos]["label"] == guessed),
                        })

                    # 원본 파일별 비교: 2초 2개 구간을 하나로 묶어 평균 확률로 결정.
                    file_pred = []
                    for fidx in test_files:
                        key = file_keys[fidx]
                        group_idx = ([fidx] if window == 4 else index2[key])
                        avg_probs = model.predict_proba(X[group_idx]).mean(axis=0)
                        best = str(model.classes_[int(np.argmax(avg_probs))])
                        truth = key[0]
                        file_pred.append(best)
                        all_files_actual.append(truth)
                        all_files_predicted.append(best)
                        predictions.append({
                            "window_s": window, "model": model_name, "fold": fold_id,
                            "prediction_unit": "file", "label": truth,
                            "source_file": key[1], "segment": "all",
                            "predicted": best, "correct": int(truth == best),
                        })

                    file_truths = y_file[test_files]
                    fold_acc = float(accuracy_score(file_truths, file_pred))
                    fold_acc_files.append(fold_acc)
                    fold_scores.append({
                        "window_s": window, "model": model_name, "fold": fold_id,
                        "train_files": len(train_files), "test_files": len(test_files),
                        "train_windows": len(train_idx), "test_windows": len(test_idx),
                        "file_accuracy": round(fold_acc, 6),
                        "window_accuracy": round(float(win_acc), 6),
                    })

                file_accuracy = float(accuracy_score(all_files_actual, all_files_predicted))
                window_accuracy = all_win_correct / (90 if window == 4 else 180)
                cm = confusion_matrix(all_files_actual, all_files_predicted, labels=LABELS)
                save_csv(
                    f"window_compare_confusion_{window}s_{model_name}.csv",
                    ("actual", *LABELS),
                    [{"actual": lab, **{other: int(cm[i, j]) for j, other in enumerate(LABELS)}}
                     for i, lab in enumerate(LABELS)],
                )
                summaries.append({
                    "window_s": window, "model": model_name,
                    "features": len(feature_cols), "original_files": 90,
                    "windows": 90 if window == 4 else 180,
                    "file_correct": int(np.trace(cm)),
                    "file_accuracy": round(file_accuracy, 6),
                    "window_correct": all_win_correct,
                    "window_accuracy": round(window_accuracy, 6),
                    "fold_file_std": round(float(np.std(fold_acc_files)), 6),
                })
                print(f"  {window}초 {model_name:15s} | 원본별 {file_accuracy:6.2%}"
                      f" | 윈도우별 {window_accuracy:6.2%}")

    print("[3/3] 결과 파일 저장")
    save_csv("window_compare_summary.csv", (
        "window_s", "model", "features", "original_files", "windows",
        "file_correct", "file_accuracy", "window_correct", "window_accuracy",
        "fold_file_std",
    ), summaries)
    save_csv("window_compare_fold_scores.csv", (
        "window_s", "model", "fold", "train_files", "test_files",
        "train_windows", "test_windows", "file_accuracy", "window_accuracy",
    ), fold_scores)
    save_csv("window_compare_predictions.csv", (
        "window_s", "model", "fold", "prediction_unit", "label", "source_file",
        "segment", "predicted", "correct",
    ), predictions)
    print("완료: features/window_compare_summary.csv")
    print("참고: 최종 모델은 저장하지 않으며, 실시간 추론 성능은 별도 시험이 필요합니다.")


if __name__ == "__main__":
    main()

