"""예제 02: pandas로 열을 선택하고 기초 통계값 계산하기.

준비물: practice_still.csv, practice_moving.csv
실행: python 02_pandas_statistics.py
"""

from pathlib import Path
import pandas as pd

FOLDER = Path(__file__).resolve().parent

# ------------------------------------------------------------
# 1. CSV 파일 읽기
# ------------------------------------------------------------
# pd.read_csv()는 3회차 basic_statistics.py에서도 사용하는 기능이다.
still = pd.read_csv(FOLDER / "practice_still.csv")
moving = pd.read_csv(FOLDER / "practice_moving.csv")

# ------------------------------------------------------------
# 2. 한 개의 열에 대한 통계값 계산
# ------------------------------------------------------------
# df["az"] : Z축 가속도 열만 선택한다.
# mean()  : 평균
# std()   : 표준편차 (pandas 기본값은 표본 표준편차, ddof=1)
# min()   : 최솟값
# max()   : 최댓값
print("[정지 상태의 Z축 가속도]")
print(f"평균    : {still['az'].mean():.3f} g")
print(f"표준편차: {still['az'].std():.3f} g")
print(f"최솟값  : {still['az'].min():.3f} g")
print(f"최댓값  : {still['az'].max():.3f} g")

# ------------------------------------------------------------
# 3. 여러 열에 대한 통계값을 한꺼번에 계산
# ------------------------------------------------------------
# 3회차 basic_statistics.py의 핵심 코드와 같은 방식이다.
# columns에는 분석할 여섯 축을 지정한다. (time은 제외)
columns = ["ax", "ay", "az", "gx", "gy", "gz"]

# df[columns] : 여섯 축의 열만 선택
# agg()       : 평균, 표준편차, 최솟값, 최댓값을 한 번에 계산
# round(3)    : 결과를 소수점 셋째 자리까지 표시
#               원본 CSV 값은 변경되지 않는다.
print("\n[정지 상태: 전체 통계]")
print(still[columns].agg(["mean", "std", "min", "max"]).round(3))

print("\n[움직임 상태: 전체 통계]")
print(moving[columns].agg(["mean", "std", "min", "max"]).round(3))

# ------------------------------------------------------------
# 4. 데이터 해석을 위한 질문
# ------------------------------------------------------------
print("\n[생각해 보기]")
print("1. 정지 상태와 움직임 상태의 표준편차는 어떻게 다른가?")
print("2. 가장 크게 변화한 가속도 축은 어느 축인가?")
print("3. 정지 상태에서 Z축 평균이 0g가 아닌 이유는 무엇인가?")
