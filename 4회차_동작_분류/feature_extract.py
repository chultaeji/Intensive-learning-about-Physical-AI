"""경희대학교 Physical AI 4회차 - MPU6050 센서 데이터 특징 추출.

최종 실습 디렉터리 구조:
    ~/workspace/Random_forest/
    ├── data_collection.py              # 센서 데이터 수집 (별도 프로그램)
    ├── feature_extract.py              # 이 파일
    ├── model_train.py                  # Decision Tree / Random Forest 학습
    ├── motion_data/                    # data_collection.py가 생성하는 CSV
    │   ├── stationary/stationary_001.csv ... stationary_010.csv
    │   ├── linear/linear_001.csv ... linear_010.csv
    │   └── circular/circular_001.csv ... circular_010.csv
    ├── features/                       # 이 프로그램이 자동 생성
    └── models/                         # model_train.py가 자동 생성

입력: motion_data/{stationary,linear,circular}/*.csv
      CSV 열: time, ax, ay, az, gx, gy, gz
      50Hz로 5초 측정한 뒤 최초 1초를 제외한 4초 / 200행 데이터.

출력: features/features_4s.csv     측정 파일 하나당 특징 샘플 하나
      features/features_2s.csv     측정 파일 하나당 특징 샘플 둘
      features/feature_summary.csv  상태별 주요 특징 통계

추출 특징 15개:
      가속도/각속도 6축 평균 6개, 표준편차 6개,
      가속도 변동 RMS, 각속도 변동 RMS, 가속도 방향 집중도.

실행:
    cd ~/workspace/Random_forest
    python3 feature_extract.py

의존 패키지: numpy (Raspberry Pi OS의 환경에 따라 venv 사용이 필요할 수 있음)

주의: 같은 원본 파일을 2초씩 나누어 얻은 두 샘플은 독립 측정이 아닙니다.
      학습/테스트 데이터를 나눌 때 반드시 원본 파일 단위로 분리하세요.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"

LABELS = ("stationary", "linear", "circular")
RAW_COLUMNS = ("time", "ax", "ay", "az", "gx", "gy", "gz")
AXES = ("ax", "ay", "az", "gx", "gy", "gz")
FEATURE_COLUMNS = (
    tuple(f"{axis}_mean" for axis in AXES)
    + tuple(f"{axis}_std" for axis in AXES)
    + ("acc_var_rms", "gyro_var_rms", "acc_pc1_ratio")
)
META_COLUMNS = ("label", "source_file", "segment", "start_s", "end_s")


def csv_files(data_dir: Path, label: str) -> list[Path]:
    """motion_data/운동상태/ 아래 원시 CSV 파일을 파일명 순으로 가져옵니다."""
    folder = data_dir / label
    if not folder.is_dir():
        raise FileNotFoundError(f"운동 상태 디렉터리가 없습니다: {folder}")
    files = sorted(folder.glob(f"{label}_*.csv"))
    if not files:
        raise FileNotFoundError(f"측정 CSV가 없습니다: {folder}/{label}_*.csv")
    return files


def read_raw(path: Path) -> np.ndarray:
    """원시 CSV의 헤더, 개수, 숫자값 및 시간 증가 여부를 확인합니다."""
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not set(RAW_COLUMNS).issubset(reader.fieldnames):
            raise ValueError(f"필수 열(time, ax, ay, az, gx, gy, gz)이 없습니다: {path}")
        data = np.asarray(
            [[float(row[column]) for column in RAW_COLUMNS] for row in reader],
            dtype=float,
        )

    if data.shape != (200, 7):
        raise ValueError(f"CSV 데이터가 200행 x 7열이어야 합니다: {path} (실제 {data.shape})")
    if not np.isfinite(data).all():
        raise ValueError(f"NaN 또는 무한대가 포함되어 있습니다: {path}")
    if not np.all(np.diff(data[:, 0]) > 0):
        raise ValueError(f"시간 데이터가 증가하지 않습니다: {path}")
    return data


def calculate_features(data: np.ndarray) -> dict[str, float]:
    """원시 데이터 한 구간(4초 또는 2초)에서 특징값 15개를 계산합니다."""
    raw = data[:, 1:]  # 시각(time)을 제외한 6축 데이터
    means = np.mean(raw, axis=0)
    stds = np.std(raw, axis=0, ddof=0)

    acc = raw[:, :3]
    gyro = raw[:, 3:]
    acc_centered = acc - np.mean(acc, axis=0)
    gyro_centered = gyro - np.mean(gyro, axis=0)

    # 3축 변동 벡터의 크기 제곱을 평균한 뒤 제곱근을 구합니다.
    # 센서의 고정 자세 및 평균 중력 가속도 영향을 일부 제거하는 효과가 있습니다.
    acc_var_rms = float(np.sqrt(np.mean(np.sum(acc_centered**2, axis=1))))
    gyro_var_rms = float(np.sqrt(np.mean(np.sum(gyro_centered**2, axis=1))))

    # 가속도 공분산 행렬의 최대 고유값 / 고유값 전체 합.
    # 직선 왕복 운동은 한 방향 집중도가 높고, 원 운동은 낮을 가능성이 있습니다.
    # 정지 상태에서는 변화가 매우 작아 이 값이 센서 잡음에 민감할 수 있습니다.
    covariance = np.cov(acc, rowvar=False)
    eigenvalues = np.linalg.eigvalsh(covariance)
    total_variance = float(eigenvalues.sum())
    pc1_ratio = float(eigenvalues[-1] / total_variance) if total_variance > 1e-12 else 0.0

    result = {f"{axis}_mean": float(v) for axis, v in zip(AXES, means)}
    result.update({f"{axis}_std": float(v) for axis, v in zip(AXES, stds)})
    result.update({
        "acc_var_rms": acc_var_rms,
        "gyro_var_rms": gyro_var_rms,
        "acc_pc1_ratio": pc1_ratio,
    })
    return result


def create_datasets(data_dir: Path = DATA_DIR, out_dir: Path = FEATURE_DIR) -> None:
    """세 운동 상태의 CSV를 읽어 4초·2초 특징 CSV를 생성합니다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = []

    for window_sec, samples_per_window in ((4, 200), (2, 100)):
        rows = []
        for label in LABELS:
            # 실제 파일 위치: Random_forest/motion_data/<label>/*.csv
            for file in csv_files(data_dir, label):
                data = read_raw(file)
                # 구간 번호는 4초 방식: 1, 2초 방식: 1과 2
                for segment, start in enumerate(range(0, 200, samples_per_window), 1):
                    chunk = data[start:start + samples_per_window]
                    row = {
                        "label": label,
                        "source_file": file.name,
                        "segment": segment,
                        "start_s": start / 50.0,
                        "end_s": (start + samples_per_window) / 50.0,
                    }
                    row.update(calculate_features(chunk))
                    rows.append(row)

        output_file = out_dir / f"features_{window_sec}s.csv"
        with output_file.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=(*META_COLUMNS, *FEATURE_COLUMNS))
            writer.writeheader()
            writer.writerows(rows)

        print(f"\n[{window_sec}초 단위] 총 {len(rows)}개 특징 샘플 -> {output_file}")
        for label in LABELS:
            subset = [row for row in rows if row["label"] == label]
            print(f"  {label:<11s}: {len(subset)}개")
            for feature in ("acc_var_rms", "gyro_var_rms", "acc_pc1_ratio"):
                vals = [row[feature] for row in subset]
                summary.append({
                    "window_s": window_sec,
                    "label": label,
                    "feature": feature,
                    "sample_count": len(subset),
                    "min": min(vals),
                    "mean": sum(vals) / len(vals),
                    "max": max(vals),
                })

    summary_file = out_dir / "feature_summary.csv"
    with summary_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=("window_s", "label", "feature", "sample_count", "min", "mean", "max"),
        )
        writer.writeheader()
        writer.writerows(summary)
    print(f"\n특징 요약 결과 -> {summary_file}")
    print("참고: 2초 방식에서 샘플 수가 2배가 되어도 독립 측정 횟수는 동일합니다.")


def main() -> None:
    parser = argparse.ArgumentParser(description="MPU6050 센서 데이터 특징 추출 (4초 / 2초)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                        help="원시 CSV 폴더 위치 (기본: Random_forest/motion_data)")
    parser.add_argument("--out-dir", type=Path, default=FEATURE_DIR,
                        help="특징 CSV 저장 위치 (기본: Random_forest/features)")
    args = parser.parse_args()
    create_datasets(args.data_dir, args.out_dir)


if __name__ == "__main__":
    main()

