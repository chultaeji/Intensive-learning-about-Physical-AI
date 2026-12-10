
import pandas as pd

still = pd.read_csv("mpu_still_50Hz.csv")
moving = pd.read_csv("mpu_moving_50Hz.csv")

columns = ["ax", "ay", "az", "gx", "gy", "gz"]

print("정지 상태")
print(still[columns].agg(["mean", "std", "min", "max"]).round(2))

print("\n움직임 상태")
print(moving[columns].agg(["mean", "std", "min", "max"]).round(2))
