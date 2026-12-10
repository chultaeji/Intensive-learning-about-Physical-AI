import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("mpu_still_50hz.csv")

# 정지 상태의 Y축 각속도 5초 구간
original = df["gy"].iloc[:250].copy().reset_index(drop=True)

# 이상값을 인위적으로 삽입
modified = original.copy()
modified.iloc[125] += 1.0

time = original.index / 50

fig, axes = plt.subplots(2, 1, figsize=(10, 6))

axes[0].plot(time, original)
axes[0].set_title("Original Data")
axes[0].grid(True)

axes[1].plot(time, modified)
axes[1].scatter(time[125], modified.iloc[125], color="red")
axes[1].set_title("Data with Artificial Outlier")
axes[1].set_xlabel("Time (s)")
axes[1].grid(True)

plt.tight_layout()
plt.show()