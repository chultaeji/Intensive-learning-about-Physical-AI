"""MPU6050 CSV 파일 두 개를 지정하여 가속도 편차 산점도를 비교합니다.

실행 (Raspberry Pi SSH 터미널):
    cd ~/workspace/Random_forest
    python3 acc_deviation_scatter.py

전제: data_collection.py에서 처음 1초를 이미 버리고
      유효한 4초(약 200행)만 CSV에 저장한 경우입니다.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # SSH(화면 없는 환경)에서도 PNG 저장
import matplotlib.pyplot as plt
from matplotlib import font_manager

# ================================================================
# [사용자가 수정할 부분] 비교할 CSV 파일 두 개를 직접 지정하세요.
# 파일 경로는 이 .py 파일이 있는 폴더를 기준으로 작성합니다.
# 양쪽 모두 linear 파일로 설정하여 방향이 다른 왕복 운동을 비교할 수도 있습니다.
# ================================================================
LEFT_CSV = "motion_data/linear/linear_010.csv"
RIGHT_CSV = "motion_data/circular/circular_030.csv"

LEFT_TITLE = "직선 왕복 운동"
RIGHT_TITLE = "원 운동"

# 0: 저장된 CSV의 1~100행 (원래 측정 시간 1~3초)
# 1: 저장된 CSV의 101~200행 (원래 측정 시간 3~5초)
WINDOW_INDEX = 0

OUTPUT_FILE = "acc_deviation_xy.png"
# ================================================================

ROOT = Path(__file__).resolve().parent
N_SAMPLES = 100  # 50Hz x 2초


def set_korean_font_if_available():
    candidates = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/malgun.ttf",
    ]
    for filename in candidates:
        font_path = Path(filename)
        if font_path.is_file():
            font_manager.fontManager.addfont(str(font_path))
            plt.rcParams["font.family"] = font_manager.FontProperties(
                fname=str(font_path)
            ).get_name()
            plt.rcParams["axes.unicode_minus"] = False
            return True
    return False


def resolve_csv(filename):
    path = Path(filename).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        raise FileNotFoundError(
            f"CSV 파일을 찾지 못했습니다: {path}\n"
            "코드 상단의 LEFT_CSV 또는 RIGHT_CSV 파일명을 확인하세요."
        )
    return path


def load_xy_deviation(path):
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    if not {"ax", "ay"}.issubset(df.columns):
        raise ValueError(f"{path.name}: 'ax', 'ay' 열이 필요합니다.")

    start = WINDOW_INDEX * N_SAMPLES
    stop = start + N_SAMPLES
    if len(df) < stop:
        raise ValueError(
            f"{path.name}: {stop}개 이상의 측정 행이 필요하지만 "
            f"{len(df)}개만 있습니다."
        )

    # 지정한 2초 구간만 선택하고, 그 구간의 각 축 평균을 뺍니다.
    xy = df.iloc[start:stop][["ax", "ay"]].apply(
        pd.to_numeric, errors="raise"
    ).to_numpy(dtype=float)
    if not np.isfinite(xy).all():
        raise ValueError(f"{path.name}: 유효하지 않은 측정값(NaN/Inf)이 있습니다.")
    deviation = xy - xy.mean(axis=0)
    return deviation[:, 0], deviation[:, 1]


def main():
    if WINDOW_INDEX not in (0, 1):
        raise ValueError("WINDOW_INDEX는 0 또는 1로 설정하세요.")

    files = [resolve_csv(LEFT_CSV), resolve_csv(RIGHT_CSV)]
    titles = [LEFT_TITLE, RIGHT_TITLE]
    datasets = [load_xy_deviation(path) for path in files]
    use_korean = set_korean_font_if_available()

    # 두 그래프를 같은 축 범위로 표시하여 분포 모양을 비교합니다.
    extent = max(float(np.max(np.abs(v))) for pair in datasets for v in pair)
    extent = max(extent * 1.12, 0.01)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.8), constrained_layout=True)
    for ax, (dx, dy), path, title in zip(axes, datasets, files, titles):
        ax.scatter(dx, dy, s=19, alpha=0.8)
        ax.axhline(0, lw=0.8, alpha=0.5)
        ax.axvline(0, lw=0.8, alpha=0.5)
        ax.set_xlim(-extent, extent)
        ax.set_ylim(-extent, extent)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(r"$\Delta a_X[i]$")
        ax.set_ylabel(r"$\Delta a_Y[i]$")
        # 한글 폰트가 없다면 파일명만 표시하여 네모(□) 글자 방지
        graph_title = f"{title}\n({path.name})" if use_korean else path.name
        ax.set_title(graph_title, fontsize=12, weight="bold")
        ax.grid(True, alpha=0.2)

    output = ROOT / OUTPUT_FILE
    fig.savefig(output, dpi=220, bbox_inches="tight")
    plt.close(fig)

    print("왼쪽 CSV:", files[0])
    print("오른쪽 CSV:", files[1])
    print(f"선택 구간: {WINDOW_INDEX + 1}번째 2초 ({N_SAMPLES}행)")
    print("저장된 그래프:", output)


if __name__ == "__main__":
    main()

