"""예제 03: pandas로 읽은 데이터를 matplotlib으로 시각화하기.

준비물: practice_still.csv, practice_moving.csv
실행: python 03_pandas_visualization.py
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

FOLDER = Path(__file__).resolve().parent

# ------------------------------------------------------------
# 1. 두 개의 CSV 파일을 DataFrame으로 읽기
# ------------------------------------------------------------
still = pd.read_csv(FOLDER / "practice_still.csv")
moving = pd.read_csv(FOLDER / "practice_moving.csv")

# ------------------------------------------------------------
# 2. 그래프를 그릴 영역 만들기
# ------------------------------------------------------------
# subplots(2, 1) : 그래프를 위아래로 두 개 배치한다.
# sharex=True  : 두 그래프가 X축을 공유한다.
# sharey=True  : 두 그래프의 Y축 범위를 같게 맞춘다.
#                따라서 정지/움직임의 변동 폭을 공정하게 비교하기 쉽다.
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True, sharey=True)

# ------------------------------------------------------------
# 3. 가속도 3축(ax, ay, az)의 시간 변화 그리기
# ------------------------------------------------------------
# DataFrame에서 df["time"]은 시간 데이터,
# df["ax"]는 X축 가속도 데이터이다.
for plot_area, (title, df) in zip(
    axes,
    [("Still", still), ("Moving", moving)]
):
    for axis_name in ["ax", "ay", "az"]:
        plot_area.plot(
            df["time"],          # X축: 시간(초)
            df[axis_name],       # Y축: 해당 축의 가속도(g)
            label=axis_name.upper()
        )

    plot_area.set_title(f"Acceleration - {title}")
    plot_area.set_ylabel("Acceleration (g)")
    plot_area.grid(True)
    plot_area.legend()

# 아래쪽 그래프에만 시간 축 제목을 표시
axes[1].set_xlabel("Time (s)")

# 그래프 사이의 간격을 자동으로 조정
plt.tight_layout()

# 화면에 그래프 표시 (닫으면 프로그램이 종료됨)
plt.show()

# 이번 실습은 가속도 그래프만 그린다.
# 실제 3회차 mpu_visualize.py에서는 각속도(gx, gy, gz)도 시각화한다.
