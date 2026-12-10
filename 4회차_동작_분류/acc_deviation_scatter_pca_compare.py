"""4회차 추가 실습: XY(2축) PCA와 XYZ(3축) PCA의 방향 집중도 비교.

실행 (Raspberry Pi 5 SSH 터미널):
    cd ~/workspace/Random_forest
    python3 acc_deviation_scatter_pca_compare.py

전제: data_collection.py가 최초 1초를 제거하고 4초 유효 데이터
(50Hz에서 약 200행)를 CSV에 저장합니다.

산점도 + 파란 방향선 : XY 평면의 측정 편차와 2차원 PC1
acc_pc1_ratio (3D) : X, Y, Z 모든 축의 편차로 구한 PC1 분산비
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # SSH에서도 그림 창 없이 PNG 저장
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd


# ================================================================
# [학생이 수정할 부분] 비교할 CSV 파일과 실습 구간
# ================================================================
LEFT_CSV = "motion_data/linear/linear_010.csv"
RIGHT_CSV = "motion_data/circular/circular_030.csv"

LEFT_TITLE = "직선 왕복 운동"
RIGHT_TITLE = "원 운동"

# 0: 저장된 CSV 1~100행 (원래 측정 시간 1~3초)
# 1: 저장된 CSV 101~200행 (원래 측정 시간 3~5초)
WINDOW_INDEX = 0

OUTPUT_FILE = "acc_deviation_pca_2d_vs_3d.png"
# ================================================================

ROOT = Path(__file__).resolve().parent
N_SAMPLES = 100  # 50Hz x 2초


def use_korean_font_if_available():
    """가용 한글 글꼴이 없다면 그래프 제목은 CSV 파일명으로 표시."""
    candidates = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/malgun.ttf",
    ]
    for file in candidates:
        path = Path(file)
        if path.is_file():
            font_manager.fontManager.addfont(str(path))
            plt.rcParams["font.family"] = font_manager.FontProperties(
                fname=str(path)
            ).get_name()
            plt.rcParams["axes.unicode_minus"] = False
            return True
    return False


def resolve_csv(path_text):
    path = Path(path_text).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        raise FileNotFoundError(f"CSV 파일을 찾지 못했습니다: {path}")
    return path


def load_deviation(path):
    """선택한 2초 구간의 3축 가속도 평균 기준 편차 (100 x 3)."""
    data = pd.read_csv(path, encoding="utf-8-sig")
    data.columns = data.columns.str.strip()
    columns = ["ax", "ay", "az"]
    if not set(columns).issubset(data.columns):
        raise ValueError(f"{path.name}: CSV에 ax, ay, az 열이 필요합니다.")

    start = N_SAMPLES * WINDOW_INDEX
    stop = start + N_SAMPLES
    if len(data) < stop:
        raise ValueError(
            f"{path.name}: {stop}행 이상 필요하지만 측정 행은 {len(data)}개입니다. "
            "처음 1초가 CSV에 이미 제거되어 있는지 확인하세요."
        )
    values = data.iloc[start:stop][columns].apply(
        pd.to_numeric, errors="raise"
    ).to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{path.name}: NaN/Inf 값이 포함되어 있습니다.")
    return values - values.mean(axis=0)


def pca_pc1_ratio(centered):
    """공분산의 최대 고유값 / 모든 고유값 합; PC1 단위방향 벡터 반환."""
    covariance = np.cov(centered, rowvar=False)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    eigenvalues = np.maximum(eigenvalues, 0.0)  # 수치 오차 보정
    total = float(np.sum(eigenvalues))
    if total < 1e-15:
        return float("nan"), None  # 정지/완전 무변동: 방향 해석 불가
    return float(eigenvalues[-1] / total), eigenvectors[:, -1]


def main():
    if WINDOW_INDEX not in (0, 1):
        raise ValueError("WINDOW_INDEX는 0 또는 1이어야 합니다.")

    paths = [resolve_csv(LEFT_CSV), resolve_csv(RIGHT_CSV)]
    deviations = [load_deviation(path) for path in paths]
    labels = [LEFT_TITLE, RIGHT_TITLE]
    has_korean = use_korean_font_if_available()

    # 동일한 두 축 범위를 사용하여 분포를 직접 비교
    extent = max(float(np.abs(d[:, :2]).max()) for d in deviations)
    extent = max(extent * 1.12, 0.01)

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.4), constrained_layout=True)
    print(f"선택 구간: CSV의 {WINDOW_INDEX + 1}번째 2초 ({N_SAMPLES}행)")
    print(f"{'CSV 파일':<23} {'XY(2D) PC1':>12} {'XYZ(3D) PC1':>14} {'차이(3D-2D)':>14}")
    print("-" * 70)

    for ax, path, label, delta in zip(axes, paths, labels, deviations):
        xy = delta[:, :2]
        ratio_2d, direction_xy = pca_pc1_ratio(xy)
        ratio_3d, _ = pca_pc1_ratio(delta)

        ax.scatter(xy[:, 0], xy[:, 1], s=22, alpha=0.8, label="Samples")
        ax.axhline(0, lw=0.9, alpha=0.5)
        ax.axvline(0, lw=0.9, alpha=0.5)

        # 이 직선은 2D(X-Y) PC1 방향! 3D PC1을 투영한 것이 아님.
        if direction_xy is not None:
            t = extent / max(abs(direction_xy[0]), abs(direction_xy[1]))
            endpoints = np.stack((-t * direction_xy, t * direction_xy))
            ax.plot(
                endpoints[:, 0], endpoints[:, 1], lw=2.0,
                label="XY (2D) PC1 direction", zorder=4
            )

        ax.set_xlim(-extent, extent)
        ax.set_ylim(-extent, extent)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(r"$\Delta a_X[i]$")
        ax.set_ylabel(r"$\Delta a_Y[i]$")
        name = f"{label} ({path.name})" if has_korean else path.name
        ax.set_title(
            f"{name}\n"
            f"XY (2D) PC1 ratio = {ratio_2d:.3f}\n"
            f"XYZ (3D) acc_pc1_ratio = {ratio_3d:.3f}",
            fontsize=10.5, weight="bold"
        )
        ax.grid(True, alpha=0.22)
        ax.legend(loc="upper left", fontsize=7.6)
        print(f"{path.name:<23} {ratio_2d:>12.4f} {ratio_3d:>14.4f} "
              f"{(ratio_3d - ratio_2d):>14.4f}")

    output = ROOT / OUTPUT_FILE
    fig.savefig(output, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("\n그래프 저장:", output)
    print("※ 선은 X-Y 평면에서 찾은 2차원 PC1 방향입니다.")
    print("※ acc_pc1_ratio(3D)는 X-Y-Z 세 축으로 계산한 값입니다.")
    print("※ 2D와 3D는 분산비의 분모에 포함하는 축이 달라 값이 다릅니다.")
    print("※ 비율이 높다는 것은 운동 거리나 분류 정확도가 높다는 뜻이 아닙니다.")


if __name__ == "__main__":
    main()

