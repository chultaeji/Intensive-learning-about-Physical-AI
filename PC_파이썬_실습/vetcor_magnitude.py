
"""MPU6050/MPU6500 가속도 벡터 크기 계산 및 시각화"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# CSV 파일은 Python 소스 코드와 같은 폴더에 저장
FOLDER = Path(__file__).resolve().parent

files = [
    ("Still", "mpu_still_50Hz.csv"),
    ("Moving", "mpu_moving_50Hz.csv")
]

plt.figure(figsize=(10, 5))

for label, filename in files:
    # CSV 파일 읽기
    df = pd.read_csv(FOLDER / filename)

    # 3축 가속도의 벡터 크기 계산 (단위: g)
    df["mag"] = np.sqrt(
        df["ax"]**2 + df["ay"]**2 + df["az"]**2
    )

    # 시간에 따른 가속도 벡터 크기 시각화
    plt.plot(
        df["time"], df["mag"],
        label=label, linewidth=1.2
    )

    # 평균과 표준편차 출력
    print(
        f"{label}: "
        f"mean={df['mag'].mean():.3f} g, "
        f"std={df['mag'].std():.3f} g"
    )

# 정지 상태에서의 기준값 1g 표시
plt.axhline(
    1.0, linestyle="--",
    color="gray", label="1g reference"
)

plt.title("Acceleration Vector Magnitude")
plt.xlabel("Time (s)")
plt.ylabel("|a| (g)")
plt.legend()
plt.grid(True, alpha=0.35)
plt.tight_layout()
plt.show()
