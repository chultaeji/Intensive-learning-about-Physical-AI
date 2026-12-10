"""Visualize stationary and moving MPU6050/6500 CSV recordings.

Requires: python -m pip install pandas matplotlib
CSV columns: time,ax,ay,az,gx,gy,gz
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# Change these two names to match your downloaded CSV filenames.
STILL_FILE = "mpu_still_10Hz.csv"
MOVING_FILE = "mpu_moving_10Hz.csv"

COLUMNS = ["time", "ax", "ay", "az", "gx", "gy", "gz"]


def load_csv(filename):
    path = Path(__file__).resolve().parent / filename
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")
    df = pd.read_csv(path)
    missing = [column for column in COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing CSV columns in {filename}: {missing}")
    for column in COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="raise")
    return df.sort_values("time").reset_index(drop=True)


def common_ylim(df1, df2, columns):
    # Use the same Y-axis range for both recordings, within one sensor type.
    all_values = pd.concat([df1[columns], df2[columns]], ignore_index=True)
    minimum = all_values.min().min()
    maximum = all_values.max().max()
    padding = max((maximum - minimum) * 0.08, 0.05)
    return minimum - padding, maximum + padding


def draw_chart(df, title, columns, ylabel, ylim):
    plt.figure(figsize=(9, 4.5))
    for column in columns:
        plt.plot(df["time"], df[column], label=column.upper(), linewidth=1.5)
    plt.title(title)
    plt.xlabel("Time (s)")
    plt.ylabel(ylabel)
    plt.ylim(*ylim)
    plt.grid(True, alpha=0.35)
    plt.legend()
    plt.tight_layout()


def main():
    still = load_csv(STILL_FILE)
    moving = load_csv(MOVING_FILE)
    accel_ylim = common_ylim(still, moving, ["ax", "ay", "az"])
    gyro_ylim = common_ylim(still, moving, ["gx", "gy", "gz"])

    draw_chart(still, "Stationary - Acceleration", ["ax", "ay", "az"],
               "Acceleration (g)", accel_ylim)
    draw_chart(moving, "Moving - Acceleration", ["ax", "ay", "az"],
               "Acceleration (g)", accel_ylim)
    draw_chart(still, "Stationary - Angular velocity", ["gx", "gy", "gz"],
               "Angular velocity (deg/s)", gyro_ylim)
    draw_chart(moving, "Moving - Angular velocity", ["gx", "gy", "gz"],
               "Angular velocity (deg/s)", gyro_ylim)

    print(f"Stationary: {len(still)} samples, {still['time'].iloc[-1]:.2f} s last timestamp")
    print(f"Moving:     {len(moving)} samples, {moving['time'].iloc[-1]:.2f} s last timestamp")
    plt.show()


if __name__ == "__main__":
    main()

