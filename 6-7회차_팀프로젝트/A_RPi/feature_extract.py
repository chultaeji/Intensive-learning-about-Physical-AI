
"""경희대학교 Physical AI 6회차 - MPU6050 특징 추출.

작업 폴더:
    ~/workspace/6.Project/A_Rpi/

입력:
    motion_data/
        stationary/
        normal_vibration/
        linear/
        circular/

    각 CSV: time, ax, ay, az, gx, gy, gz
    50Hz, 200행 (최초 1초 제외한 4초 데이터)

출력:
    features/features_4s.csv
    features/features_2s.csv
    features/feature_summary.csv

특징 15개:
    6축 평균 6개
    6축 표준편차 6개
    가속도 변동 RMS 1개
    각속도 변동 RMS 1개
    가속도 방향 집중도 1개

주의:
    동일한 원본 CSV에서 추출한 2초 구간 2개는
    서로 독립적인 측정이 아닙니다.
    교차검증 시 원본 파일 단위로 분리해야 합니다.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "motion_data"
FEATURE_DIR = ROOT / "features"

# 6회차: 정상 가동(미소 진동) 클래스 추가
LABELS = (
    "stationary",
    "normal_vibration",
    "linear",
    "circular",
)

RAW_COLUMNS = (
    "time", "ax", "ay", "az", "gx", "gy", "gz"
)

AXES = ("ax", "ay", "az", "gx", "gy", "gz")

FEATURE_COLUMNS = (
    tuple(f"{axis}_mean" for axis in AXES)
    + tuple(f"{axis}_std" for axis in AXES)
    + ("acc_var_rms", "gyro_var_rms", "acc_pc1_ratio")
)

META_COLUMNS = (
    "label", "source_file", "segment", "start_s", "end_s"
)


def csv_files(data_dir: Path, label: str) -> list[Path]:
    """해당 동작 상태의 원시 CSV 목록을 반환합니다."""
    folder = data_dir / label

    if not folder.is_dir():
        raise FileNotFoundError(
            f"동작 상태 폴더가 없습니다: {folder}"
        )

    files = sorted(folder.glob(f"{label}_*.csv"))

    if not files:
        raise FileNotFoundError(
            f"측정 CSV가 없습니다: {folder}/{label}_*.csv"
        )

    return files


def read_raw(path: Path) -> np.ndarray:
    """CSV 형식, 데이터 개수 및 시간 증가 여부를 확인합니다."""
    with path.open(
        "r", newline="", encoding="utf-8-sig"
    ) as f:
        reader = csv.DictReader(f)

        if (
            reader.fieldnames is None
            or not set(RAW_COLUMNS).issubset(reader.fieldnames)
        ):
            raise ValueError(
                f"필수 CSV 열이 없습니다: {path}"
            )

        data = np.asarray(
            [
                [float(row[col]) for col in RAW_COLUMNS]
                for row in reader
            ],
            dtype=float,
        )

    if data.shape != (200, 7):
        raise ValueError(
            f"CSV는 200행 x 7열이어야 합니다: "
            f"{path} (실제 {data.shape})"
        )

    if not np.isfinite(data).all():
        raise ValueError(
            f"NaN 또는 무한대가 있습니다: {path}"
        )

    if not np.all(np.diff(data[:, 0]) > 0):
        raise ValueError(
            f"시간 데이터가 증가하지 않습니다: {path}"
        )

    return data


def calculate_features(
    data: np.ndarray,
) -> dict[str, float]:
    """2초 또는 4초 구간에서 특징 15개를 계산합니다."""

    # time 열 제외
    raw = data[:, 1:]

    # 6축 평균과 표준편차
    means = np.mean(raw, axis=0)
    stds = np.std(raw, axis=0, ddof=0)

    acc = raw[:, :3]
    gyro = raw[:, 3:]

    acc_centered = acc - np.mean(acc, axis=0)
    gyro_centered = gyro - np.mean(gyro, axis=0)

    # 가속도 변동 RMS
    acc_var_rms = float(
        np.sqrt(
            np.mean(
                np.sum(acc_centered**2, axis=1)
            )
        )
    )

    # 각속도 변동 RMS
    gyro_var_rms = float(
        np.sqrt(
            np.mean(
                np.sum(gyro_centered**2, axis=1)
            )
        )
    )

    # 가속도 방향 집중도
    covariance = np.cov(acc, rowvar=False)
    eigenvalues = np.linalg.eigvalsh(covariance)

    total_variance = float(eigenvalues.sum())

    pc1_ratio = (
        float(eigenvalues[-1] / total_variance)
        if total_variance > 1e-12
        else 0.0
    )

    result = {
        f"{axis}_mean": float(value)
        for axis, value in zip(AXES, means)
    }

    result.update({
        f"{axis}_std": float(value)
        for axis, value in zip(AXES, stds)
    })

    result.update({
        "acc_var_rms": acc_var_rms,
        "gyro_var_rms": gyro_var_rms,
        "acc_pc1_ratio": pc1_ratio,
    })

    return result


def create_datasets(
    data_dir: Path = DATA_DIR,
    out_dir: Path = FEATURE_DIR,
) -> None:
    """4개 동작 상태의 4초 및 2초 특징 CSV를 생성합니다."""

    out_dir.mkdir(parents=True, exist_ok=True)
    summary = []

    # 4초: 200행 x 1구간
    # 2초: 100행 x 2구간
    for window_sec, samples_per_window in (
        (4, 200),
        (2, 100),
    ):
        rows = []

        for label in LABELS:
            for file in csv_files(data_dir, label):
                data = read_raw(file)

                for segment, start in enumerate(
                    range(0, 200, samples_per_window),
                    1,
                ):
                    chunk = data[
                        start:start + samples_per_window
                    ]

                    row = {
                        "label": label,
                        "source_file": file.name,
                        "segment": segment,
                        "start_s": start / 50.0,
                        "end_s": (
                            start + samples_per_window
                        ) / 50.0,
                    }

                    row.update(
                        calculate_features(chunk)
                    )

                    rows.append(row)

        output_file = (
            out_dir / f"features_{window_sec}s.csv"
        )

        with output_file.open(
            "w", newline="", encoding="utf-8-sig"
        ) as f:
            writer = csv.DictWriter(
                f,
                fieldnames=(
                    *META_COLUMNS,
                    *FEATURE_COLUMNS,
                ),
            )
            writer.writeheader()
            writer.writerows(rows)

        print(
            f"\n[{window_sec}초 특징] "
            f"총 {len(rows)}개 -> {output_file}"
        )

        for label in LABELS:
            subset = [
                row for row in rows
                if row["label"] == label
            ]

            print(
                f"  {label:<18s}: "
                f"{len(subset)}개"
            )

            for feature in (
                "acc_var_rms",
                "gyro_var_rms",
                "acc_pc1_ratio",
            ):
                values = [
                    row[feature] for row in subset
                ]

                summary.append({
                    "window_s": window_sec,
                    "label": label,
                    "feature": feature,
                    "sample_count": len(subset),
                    "min": min(values),
                    "mean": sum(values) / len(values),
                    "max": max(values),
                })

    summary_file = (
        out_dir / "feature_summary.csv"
    )

    with summary_file.open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=(
                "window_s",
                "label",
                "feature",
                "sample_count",
                "min",
                "mean",
                "max",
            ),
        )
        writer.writeheader()
        writer.writerows(summary)

    print(f"\n특징 요약 저장: {summary_file}")
    print(
        "주의: 2초 특징 샘플 2개는 "
        "동일한 원본 측정에서 생성됩니다."
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "MPU6050 4개 동작 상태 특징 추출"
        )
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="원시 CSV 폴더",
    )

    parser.add_argument(
        "--out-dir",
        type=Path,
        default=FEATURE_DIR,
        help="특징 CSV 저장 폴더",
    )

    args = parser.parse_args()

    create_datasets(
        args.data_dir,
        args.out_dir,
    )


if __name__ == "__main__":
    main()
