"""예제 01: Excel 파일 읽기, DataFrame 확인, CSV 파일로 저장하기.

준비물: practice_mpu_data.xlsx (이 Python 파일과 같은 폴더)
실행: python 01_pandas_excel_to_csv.py
"""

from pathlib import Path
import pandas as pd

# ------------------------------------------------------------
# 1. 엑셀 파일 읽기
# ------------------------------------------------------------
# __file__ : 지금 실행 중인 Python 파일의 경로
# .parent  : 해당 Python 파일이 들어 있는 폴더
# 이렇게 지정하면 VS Code에서 실행 위치가 달라도 파일을 쉽게 찾을 수 있다.
FOLDER = Path(__file__).resolve().parent
EXCEL_FILE = FOLDER / "practice_mpu_data.xlsx"

# read_excel()은 엑셀(.xlsx)을 읽어 DataFrame(표 형태의 데이터)으로 만든다.
# 엑셀 파일 읽기에는 pandas와 함께 openpyxl 패키지가 필요하다.
df = pd.read_excel(EXCEL_FILE)

# ------------------------------------------------------------
# 2. DataFrame의 기본 구조 확인하기
# ------------------------------------------------------------
print("[전체 데이터의 앞쪽 5행]")
print(df.head())  # head() : 표의 첫 5행 표시

print("\n[열 이름]")
print(df.columns.tolist())  # 표에 어떤 열(column)이 있는지 확인

print("\n[행과 열의 개수]")
print(df.shape)  # (행의 개수, 열의 개수) 형태로 출력

# 대괄호 1개: 열 1개를 선택 -> Series(한 열의 데이터)
print("\n[X축 가속도: ax 열]")
print(df["ax"].head())

# 대괄호 2개: 열 여러 개를 선택 -> DataFrame(표)
print("\n[3축 가속도: ax, ay, az 열]")
print(df[["ax", "ay", "az"]].head())

# ------------------------------------------------------------
# 3. 정지 상태와 움직임 상태를 분리하기
# ------------------------------------------------------------
# 현재 연습용 Excel에는 state 열이 있다.
# .loc[행 조건, 선택할 열] : 조건에 맞는 행과 필요한 열만 선택한다.
# 실제 3회차 수업의 CSV는 state 열 없이 상태별로 따로 저장한다.
sensor_columns = ["time", "ax", "ay", "az", "gx", "gy", "gz"]

still = df.loc[df["state"] == "Still", sensor_columns]
moving = df.loc[df["state"] == "Moving", sensor_columns]

# ------------------------------------------------------------
# 4. CSV 파일로 저장하기
# ------------------------------------------------------------
# to_csv() : DataFrame을 CSV 파일로 저장
# index=False : pandas가 자동으로 만든 행 번호(0, 1, 2...)는 저장하지 않는다.
# 두 CSV의 열 구성은 실제 3회차 센서 수집 결과와 같다.
still.to_csv(FOLDER / "practice_still.csv", index=False)
moving.to_csv(FOLDER / "practice_moving.csv", index=False)

print("\n[CSV 파일 생성 완료]")
print(f"정지 상태: {len(still)}개 -> practice_still.csv")
print(f"움직임 상태: {len(moving)}개 -> practice_moving.csv")
print("\n다음 단계: python 02_pandas_statistics.py")
