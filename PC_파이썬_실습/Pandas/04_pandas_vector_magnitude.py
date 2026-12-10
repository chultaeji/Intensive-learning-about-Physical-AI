"""예제 04: pandas 열 계산과 numpy.sqrt()로 가속도 벡터 크기 구하기.

준비물: practice_still.csv, practice_moving.csv
실행: python 04_pandas_vector_magnitude.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

FOLDER = Path(__file__).resolve().parent

# ------------------------------------------------------------
# 1. CSV 파일 읽기
# ------------------------------------------------------------
still = pd.read_csv(FOLDER / "practice_still.csv")
moving = pd.read_csv(FOLDER / "practice_moving.csv")

# ------------------------------------------------------------
# 2. 새로운 열(mag) 만들기
# ------------------------------------------------------------
# 가속도 벡터 크기 공식:
# |a| = sqrt(ax^2 + ay^2 + az^2)
# np.sqrt()는 pandas의 열(여러 개의 숫자)에 한 번에 적용할 수 있다.
# df["mag"] = ... : 계산한 결과를 새로운 열로 저장한다.
for df in [still, moving]:
    df["mag"] = np.sqrt(
        df["ax"]**2 + df["ay"]**2 + df["az"]**2
    )

# ------------------------------------------------------------
# 3. 계산된 열 확인 및 평균/표준편차 출력
# ------------------------------------------------------------
print("[정지 상태에서 계산한 벡터 크기 - 첫 5행]")
print(still[["time", "mag"]].head())

# 평균과 표준편차를 변수에 담으면 f-string도 간단해진다.
for label, df in [("Still", still), ("Moving", moving)]:
    mean = df["mag"].mean()
    std = df["mag"].std()
    print(f"{label}: mean={mean:.3f} g, std={std:.3f} g")

# ------------------------------------------------------------
# 4. 정지/움직임 상태의 가속도 벡터 크기 비교
# ------------------------------------------------------------
plt.figure(figsize=(9, 4.5))
plt.plot(still["time"], still["mag"], label="Still")
plt.plot(moving["time"], moving["mag"], label="Moving")

# 센서가 정지해 있다면, 중력 때문에 벡터 크기는 대략 1g 부근이다.
# 단, 센서 오프셋/보정 상태에 따라 정확히 1.000g는 아닐 수 있다.
plt.axhline(1.0, color="gray", linestyle="--", label="1g reference")

plt.title("Acceleration Vector Magnitude")
plt.xlabel("Time (s)")
plt.ylabel("|a| (g)")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

# 생각해 보기:
# 센서를 기울이기만 하면 3축 값은 변해도 벡터 크기는 왜 약 1g일까?
# 움직이면서 측정한 벡터 크기는 왜 1g에서 벗어날 수 있을까?
