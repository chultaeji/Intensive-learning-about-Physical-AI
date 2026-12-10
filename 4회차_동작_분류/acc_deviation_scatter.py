"""Plot XY acceleration-deviation scatter plots from two measured MPU6050 CSVs.

Place this file beside the motion_data folder and run:
    python3 acc_deviation_scatter.py

Each plot uses the FIRST 100 samples (2 seconds at approximately 50 Hz)
from one post-discard CSV (the initial 1 second was already discarded
by data_collection.py in the lesson workflow).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Safe for headless SSH sessions
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "motion_data"
N_SAMPLES = 100
WINDOW_INDEX = 0  # 0: first 2 s, 1: second 2 s of a 4 s saved CSV
OUTPUT = ROOT / "acc_deviation_xy.png"


def set_korean_font_if_available():
    candidates = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:/Windows/Fonts/malgun.ttf",
    ]
    for name in candidates:
        font_path = Path(name)
        if font_path.is_file():
            font_manager.fontManager.addfont(str(font_path))
            plt.rcParams["font.family"] = font_manager.FontProperties(
                fname=str(font_path)
            ).get_name()
            plt.rcParams["axes.unicode_minus"] = False
            return True
    return False


def find_csv(category):
    folder = DATA / category
    candidates = sorted(folder.glob("*.csv"))
    if not candidates:
        raise FileNotFoundError(
            f"No CSV files found in: {folder}\n"
            "Check that this script is beside the motion_data folder."
        )
    return candidates[-1]  # highest filename, e.g. linear_030.csv


def load_xy_deviation(path):
    frame = pd.read_csv(path, encoding="utf-8-sig")
    frame.columns = frame.columns.str.strip()
    required = ("ax", "ay")
    if not all(c in frame.columns for c in required):
        raise ValueError(f"{path}: CSV must contain columns: ax, ay")

    start = WINDOW_INDEX * N_SAMPLES
    stop = start + N_SAMPLES
    if len(frame) < stop:
        raise ValueError(
            f"{path}: need at least {stop} measurement rows, got {len(frame)}"
        )
    samples = frame.iloc[start:stop]
    xy = samples.loc[:, ["ax", "ay"]].apply(pd.to_numeric, errors="raise").to_numpy()
    if not np.isfinite(xy).all():
        raise ValueError(f"{path}: non-finite acceleration value found")

    # Subtract the mean separately from each axis, for this 2-second window.
    deviation = xy - xy.mean(axis=0)
    return deviation[:, 0], deviation[:, 1]


def main():
    korean = set_korean_font_if_available()
    files = [find_csv("linear"), find_csv("circular")]
    datasets = [load_xy_deviation(path) for path in files]
    labels = (
        ["직선 왕복 운동", "원 운동"] if korean
        else ["Linear reciprocating motion", "Circular motion"]
    )

    # Shared, equal x/y scales for a fair visual comparison.
    extent = max(float(np.max(np.abs(v))) for pair in datasets for v in pair)
    extent = max(extent * 1.12, 0.01)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.8), constrained_layout=True)
    for ax, (dx, dy), title in zip(axes, datasets, labels):
        ax.scatter(dx, dy, s=19, alpha=0.8)
        ax.axhline(0, lw=0.8, alpha=0.5)
        ax.axvline(0, lw=0.8, alpha=0.5)
        ax.set(xlim=(-extent, extent), ylim=(-extent, extent))
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(r"$\Delta a_X[i]$")
        ax.set_ylabel(r"$\Delta a_Y[i]$")
        ax.set_title(title, fontsize=13, weight="bold")
        ax.grid(True, alpha=0.2)

    fig.savefig(OUTPUT, dpi=220, bbox_inches="tight")
    plt.close(fig)

    for path in files:
        print("Used:", path)
    print("Rows per class:", N_SAMPLES)
    print("Saved:", OUTPUT)


if __name__ == "__main__":
    main()

