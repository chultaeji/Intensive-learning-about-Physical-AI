"""4회차 실습: 실측 가속도 편차 산점도 + PCA 방향/집중도 비교.

Raspberry Pi 5 (SSH 터미널):
    cd ~/workspace/Random_forest
    python3 acc_deviation_scatter_pca.py

전제: data_collection.py가 최초 1초를 버리고 유효한 4초(약 200행)를
      CSV에 저장했습니다. 따라서 WINDOW_INDEX=0은 CSV의 1~100행입니다.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # SSH 접속 환경에서 창을 띄우지 않고 PNG 파일 생성
import matplotlib.pyplot as plt
from matplotlib import font_manager

# =============================================================
# [여기만 변경하세요] 서로 비교하려는 CSV 파일 두 개
# =============================================================
LEFT_CSV = "motion_data/linear/linear_010.csv"
RIGHT_CSV = "motion_data/circular/circular_030.csv"

LEFT_TITLE = "직선 왕복 운동"
RIGHT_TITLE = "원 운동"

# 0: CSV 1~100행 = 원래 측정 1~3초
# 1: CSV 101~200행 = 원래 측정 3~5초
WINDOW_INDEX = 0

OUTPUT_FILE = "acc_deviation_xy_pca.png"
# =============================================================

ROOT = Path(__file__).resolve().parent
N_SAMPLES = 100  # 50Hz x 2초


def set_korean_font_if_available():
    fonts = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/malgun.ttf",
    ]
    for name in fonts:
        path = Path(name)
        if path.is_file():
            font_manager.fontManager.addfont(str(path))
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(path)).get_name()
            plt.rcParams["axes.unicode_minus"] = False
            return True
    return False


def csv_path(filename):
    path = Path(filename).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        raise FileNotFoundError(f"CSV 파일이 없습니다: {path}")
    return path


def read_acceleration_deviation(path):
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    required = ["ax", "ay", "az"]
    if not set(required).issubset(df.columns):
        raise ValueError(f"{path.name}: ax, ay, az 열이 모두 필요합니다.")

    start = WINDOW_INDEX * N_SAMPLES
    stop = start + N_SAMPLES
    if len(df) < stop:
        raise ValueError(f"{path.name}: {stop}개 행이 필요한데 {len(df)}개입니다.")

    xyz = df.iloc[start:stop][required].apply(pd.to_numeric, errors="raise")
    xyz = xyz.to_numpy(dtype=float)
    if not np.isfinite(xyz).all():
        raise ValueError(f"{path.name}: NaN/Inf가 포함되어 있습니다.")
    return xyz - xyz.mean(axis=0)  # [Δa_X[i], Δa_Y[i], Δa_Z[i]]


def pca_ratio(centered):
    """PC1 분산비: λ_max / (λ1+...+λN); 입력은 2D 또는 3D."""
    # ddof=1 covariance. 분산비는 공통 스케일에 영향을 받지 않습니다.
    covariance = np.cov(centered, rowvar=False)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    eigenvalues = np.maximum(eigenvalues, 0.0)  # 아주 작은 음수 수치 오차 제거
    total = float(eigenvalues.sum())
    if total <= 1e-15:
        return float("nan"), None  # 거의 정지: 주축 방향이 의미 없음
    pc1 = eigenvectors[:, -1]
    ratio = float(eigenvalues[-1] / total)
    return ratio, pc1


def main():
    if WINDOW_INDEX not in (0, 1):
        raise ValueError("WINDOW_INDEX는 0 또는 1이어야 합니다.")

    paths = [csv_path(LEFT_CSV), csv_path(RIGHT_CSV)]
    centered_data = [read_acceleration_deviation(p) for p in paths]
    titles = [LEFT_TITLE, RIGHT_TITLE]
    use_korean = set_korean_font_if_available()

    # 동일한 가로/세로 축 범위를 써서 두 분포가 직접 비교되게 합니다.
    extent = max(np.max(np.abs(data[:, :2])) for data in centered_data)
    extent = max(float(extent) * 1.12, 0.01)

    fig, axes = plt.subplots(1, 2, figsize=(11.3, 5.1), constrained_layout=True)
    print(f"선택 구간: 저장된 CSV의 {WINDOW_INDEX + 1}번째 2초 ({N_SAMPLES}행)")
    for ax, path, title, deviation in zip(axes, paths, titles, centered_data):
        xy = deviation[:, :2]
        ratio_3d, _ = pca_ratio(deviation)  # 실제 수업 특징 acc_pc1_ratio
        ratio_2d, xy_pc1 = pca_ratio(xy)      # 그림에 그릴 X-Y 평면의 주축

        ax.scatter(xy[:, 0], xy[:, 1], s=22, alpha=0.8, label="Samples")
        ax.axhline(0, lw=0.9, alpha=0.5)
        ax.axvline(0, lw=0.9, alpha=0.5)

        # 2D 주성분 방향은 '직선'이므로 고유벡터 부호는 중요하지 않습니다.
        if xy_pc1 is not None:
            t = extent / max(abs(xy_pc1[0]), abs(xy_pc1[1]))
            endpoints = np.vstack([-t * xy_pc1, t * xy_pc1])
            ax.plot(endpoints[:, 0], endpoints[:, 1], lw=2.3,
                    label="XY PC1 direction", zorder=4)

        ax.set_xlim(-extent, extent)
        ax.set_ylim(-extent, extent)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(r"$\Delta a_X[i]$")
        ax.set_ylabel(r"$\Delta a_Y[i]$")
        caption = f"3D acc_pc1_ratio = {ratio_3d:.3f}"
        if use_korean:
            ax.set_title(f"{title} ({path.name})\n{caption}", weight="bold")
        else:
            ax.set_title(f"{path.name}\n{caption}", weight="bold")
        ax.grid(True, alpha=0.22)
        ax.legend(loc="upper left", fontsize=8)
        print(f"{path.name}: 3D acc_pc1_ratio={ratio_3d:.4f}, "
              f"XY 평면 PC1 분산비={ratio_2d:.4f}")

    outfile = ROOT / OUTPUT_FILE
    fig.savefig(outfile, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print("이미지 저장:", outfile)
    print("※ 표시된 직선은 X-Y 평면에서 찾은 PC1 방향입니다.")
    print("※ acc_pc1_ratio는 X-Y-Z 세 축으로 계산한 값입니다.")


if __name__ == "__main__":
    main()

