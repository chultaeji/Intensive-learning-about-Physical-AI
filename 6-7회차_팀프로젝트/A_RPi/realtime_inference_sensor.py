"""경희대 Physical AI 6회차: A 보드 동작 분류 + 온습도 통합 출력.

realtime_inference.py의 학습 모델과 실시간 추론 로직을 그대로 사용합니다.
MPU6050/6500: 50Hz 수집 → 2초 윈도우 → 1초마다 RF 추론
HTU21D: 별도 스레드에서 약 1초마다 온습도 측정
확정된 동작, 설비 상태, 온도, 습도를 딕셔너리로 출력합니다.
MQTT 발행은 7회차 realtime_mqtt.py에서 다룹니다.

실행: python3 realtime_inference_sensor.py
"""

import threading
import time

from realtime_inference import RATE, SlidingClassifier, load_model, show_result
from ria_htu21d import HTU21D
from ria_mpu6050_6500 import MPU6050_6500


class ClimateReader:
    """50Hz IMU 수집을 막지 않도록 온습도를 별도로 측정합니다."""

    def __init__(self):
        self.sensor = HTU21D(channel=1, address=0x40)
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.value = (None, None)
        self.updated_at = None
        self.thread = threading.Thread(target=self.read_loop, daemon=True)

    def read_loop(self):
        while not self.stop_event.is_set():
            try:
                temperature, humidity = self.sensor.read_temperature_humidity()
                with self.lock:
                    self.value = (round(float(temperature), 2), round(float(humidity), 2))
                    self.updated_at = time.monotonic()
            except OSError as exc:
                with self.lock:
                    self.value = (None, None)
                    self.updated_at = None
                print(f"[HTU21D] 읽기 실패: {exc}")
            self.stop_event.wait(1.0)

    def start(self):
        self.thread.start()

    def latest(self):
        with self.lock:
            if self.updated_at is None or time.monotonic() - self.updated_at > 3.0:
                return None, None
            return self.value

    def close(self):
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join()
        self.sensor.close()


def run_live(classifier):
    """기존 realtime_inference.py 실행 흐름에 온습도 출력만 추가합니다."""
    sensor = MPU6050_6500()
    climate = None

    try:
        climate = ClimateReader()
        climate.start()
        start = time.perf_counter()
        i = 0
        print("실시간 분류 + 온습도 측정 시작 (종료: Ctrl+C)")

        while True:
            wait = start + i / RATE - time.perf_counter()
            if wait > 0:
                time.sleep(wait)

            seconds = time.perf_counter() - start
            outcome = classifier.add_sample(seconds, sensor.read_all())

            if outcome is not None:
                show_result(outcome)
                if outcome["confirmed"] is not None:
                    temperature, humidity = climate.latest()
                    result = {
                        "motion": outcome["confirmed"],
                        "status": outcome["status"],
                        "temperature": temperature,
                        "humidity": humidity,
                    }
                    print(result)

            i += 1

    finally:
        if climate is not None:
            climate.close()
        sensor.close()
        print("센서 연결 종료")


def main():
    classifier = SlidingClassifier(load_model())
    try:
        run_live(classifier)
    except KeyboardInterrupt:
        print("\n사용자 요청으로 종료")


if __name__ == "__main__":
    main()

