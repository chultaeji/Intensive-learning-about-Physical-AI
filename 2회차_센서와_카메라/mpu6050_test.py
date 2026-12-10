import time  # 측정 사이에 대기 시간을 주기 위한 모듈
from ria_mpu6050_6500 import MPU6050_6500  # 센서 제어 클래스


def main():
    # I2C 1번 버스에 연결된 주소 0x68의 센서 객체 생성
    sensor = MPU6050_6500(bus=1, address=0x68)

    try:
        # 감지한 센서 모델과 장치 식별값(WHO_AM_I) 출력
        # :02X → 두 자리 대문자 16진수로 표시
        print(f"Detected: {sensor.model}, WHO_AM_I=0x{sensor.device_id:02X}")
        print("Stop with Ctrl+C. Acceleration in g, angular rate in deg/s.")

        # Ctrl+C를 누를 때까지 반복 측정
        while True:
            # X, Y, Z축의 가속도와 각속도를 읽어 변수에 저장
            # ax, ay, az: 가속도(g), gx, gy, gz: 각속도(°/s)
            ax, ay, az, gx, gy, gz = sensor.read_all()

            # 가속도를 소수점 이하 3자리로 출력
            # 1g는 지구 표면의 중력가속도 크기(약 9.81m/s²)
            # :7.3f → 전체 표시 폭 7칸, 소수점 이하 3자리
            print(f"Accel(g) X={ax:7.3f} Y={ay:7.3f} Z={az:7.3f}")

            # 각속도를 소수점 이하 2자리로 출력
            # 각속도는 각 축을 중심으로 회전하는 빠르기
            # :7.2f → 전체 표시 폭 7칸, 소수점 이하 2자리
            print(f"Gyro(deg/s) X={gx:7.2f} Y={gy:7.2f} Z={gz:7.2f}")

            # 측정 결과를 구분하기 위한 구분선 출력
            print("-" * 54)

            # 1초 대기 후 다음 측정 진행
            time.sleep(1)

    except KeyboardInterrupt:
        # 사용자가 Ctrl+C를 누르면 반복을 끝내고 종료 메시지 출력
        print("\nTest finished.")

    finally:
        # 정상 종료 또는 오류 발생 시에도 I2C 연결 자원 해제
        sensor.close()


# 이 파일을 직접 실행했을 때 main() 함수 호출
# 다른 파일에서 import한 경우에는 호출하지 않음
if __name__ == "__main__":
    main()