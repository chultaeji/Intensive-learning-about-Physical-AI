"""강사 제공 모듈: 모니터링 화면과 영상 처리.

학생은 이 파일을 수정하지 않고, 다음 인터페이스만 사용합니다.
    view = MonitorView()
    view.start_video(url)           # 5단계부터
    view.run(events, on_tick=None)  # 4단계부터

PC 코드의 MQTT 콜백은 Queue에 ("a"/"b"/"mqtt", 값)을 넣습니다.
이 모듈은 Tkinter의 메인 스레드에서 Queue를 읽어 화면을 갱신합니다.
"""
from __future__ import annotations

import io
import queue
import threading
import time
import tkinter as tk
import urllib.request
from PIL import Image, ImageTk


MOTION_KO = {
    "stationary": "정지",
    "normal_vibration": "정상 가동",
    "linear": "직선 왕복",
    "circular": "원 운동",
}
BG = "#f4f6fb"
CARD = "#ffffff"
INK = "#1d2939"
MUTED = "#667085"
BLUE = "#155eef"
GREEN = "#067647"
RED = "#b42318"
AMBER = "#b54708"


def _measurement(value, unit):
    if value is None or isinstance(value, bool):
        return "-"
    try:
        return f"{float(value):.1f} {unit}"
    except (TypeError, ValueError):
        return "-"


class MonitorView:
    """단순한 화면 API. Tkinter·영상 처리 세부 구현은 모두 내부에 둡니다."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Physical AI | A/B 보드 모니터링")
        self.root.geometry("1090x650")
        self.root.minsize(990, 610)
        self.root.configure(bg=BG)

        self.events = None
        self.on_tick = None
        self.next_tick = time.monotonic() + 1.0
        self.stopped = threading.Event()
        self.frames = queue.Queue(maxsize=1)
        self.last_video_time = 0.0
        self.photo = None
        self.video_started = False
        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _label(self, parent, value, size=12, color=INK, bold=False, bg=CARD):
        return tk.Label(parent, text=value, fg=color, bg=bg,
                        font=("맑은 고딕", size, "bold" if bold else "normal"),
                        anchor="w")

    def _card(self, parent):
        return tk.Frame(parent, bg=CARD, padx=18, pady=15,
                        highlightbackground="#dfe5f0", highlightthickness=1)

    def _build_layout(self):
        top = tk.Frame(self.root, bg=BG, padx=24, pady=17)
        top.pack(fill="x")
        self._label(top, "Physical AI  |  통합 모니터링", 20, bold=True, bg=BG).pack(anchor="w")
        self.mqtt_label = self._label(top, "MQTT: 연결 대기", 11, AMBER, bg=BG)
        self.mqtt_label.pack(anchor="w", pady=(5, 0))

        body = tk.Frame(self.root, bg=BG, padx=20)
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=BG, width=330)
        left.pack(side="left", fill="y", padx=(0, 13))
        left.pack_propagate(False)
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        a_card = self._card(left)
        a_card.pack(fill="x", pady=(0, 13))
        self._label(a_card, "A 보드 | 센서 AI", 15, bold=True).pack(anchor="w")
        self.a_online = self._label(a_card, "수신 대기", 10, AMBER)
        self.a_online.pack(anchor="w", pady=(5, 10))
        self._label(a_card, "동작 분류", 10, MUTED).pack(anchor="w")
        self.motion_label = self._label(a_card, "-", 19, bold=True)
        self.motion_label.pack(anchor="w", pady=(0, 9))
        self._label(a_card, "설비 상태", 10, MUTED).pack(anchor="w")
        self.state_label = self._label(a_card, "-", 15, bold=True)
        self.state_label.pack(anchor="w", pady=(0, 9))
        self.temp_label = self._label(a_card, "온도: -", 12)
        self.temp_label.pack(anchor="w", pady=(0, 4))
        self.humi_label = self._label(a_card, "습도: -", 12)
        self.humi_label.pack(anchor="w")

        b_card = self._card(left)
        b_card.pack(fill="x")
        self._label(b_card, "B 보드 | 비전 AI", 15, bold=True).pack(anchor="w")
        self.b_online = self._label(b_card, "수신 대기", 10, AMBER)
        self.b_online.pack(anchor="w", pady=(5, 10))
        self._label(b_card, "검출 인원", 10, MUTED).pack(anchor="w")
        self.people_label = self._label(b_card, "-", 25, bold=True)
        self.people_label.pack(anchor="w")

        v_card = self._card(right)
        v_card.pack(fill="both", expand=True)
        self._label(v_card, "B 보드 검출 영상 | HTTP", 15, bold=True).pack(anchor="w")
        self.video_label = self._label(v_card, "영상 연결 전", 10, AMBER)
        self.video_label.pack(anchor="w", pady=(4, 14))
        self.canvas = tk.Canvas(v_card, width=660, height=430,
                                bg="#101828", highlightthickness=0)
        self.canvas.pack(anchor="center", expand=True)
        self.image_item = self.canvas.create_image(330, 215, anchor="center")
        self.message_item = self.canvas.create_text(
            330, 215, text="5단계에서 HTTP 영상을 추가합니다.",
            fill="#d0d5dd", font=("맑은 고딕", 13)
        )
        self._label(self.root,
                    "실습 목표: MQTT 수신 → JSON 분석 → 최신값 저장 → 화면 표시 → 영상 → 미수신 처리",
                    10, MUTED, bg=BG).pack(anchor="w", padx=24, pady=(10, 13))

    def set_mqtt_status(self, message):
        self.mqtt_label.config(
            text=f"MQTT: {message}",
            fg=GREEN if message == "연결됨" else AMBER,
        )

    def show_a(self, data):
        motion = data.get("motion")
        self.motion_label.config(text=MOTION_KO.get(motion, str(motion or "-")))
        status = data.get("status", "-")
        self.state_label.config(
            text=status,
            fg=GREEN if status == "Normal" else RED if status == "Abnormal" else AMBER,
        )
        self.temp_label.config(text="온도: " + _measurement(data.get("temperature"), "℃"))
        self.humi_label.config(text="습도: " + _measurement(data.get("humidity"), "%RH"))
        self.a_online.config(text="수신 중", fg=GREEN)

    def show_b(self, data):
        count = data.get("person_count")
        self.people_label.config(text=f"{count}명" if type(count) is int and count >= 0 else "-")
        self.b_online.config(text="수신 중", fg=GREEN)

    def set_board_online(self, board, online):
        label = self.a_online if board == "a" else self.b_online
        label.config(text="수신 중" if online else "5초 이상 미수신", fg=GREEN if online else AMBER)
        if not online:
            if board == "a":
                self.motion_label.config(text="-")
                self.state_label.config(text="-", fg=INK)
                self.temp_label.config(text="온도: -")
                self.humi_label.config(text="습도: -")
            else:
                self.people_label.config(text="-")

    def start_video(self, url):
        """HTTP 영상 수신은 백그라운드에서 처리합니다(학생 코드 1줄)."""
        if self.video_started:
            return
        self.video_started = True
        self.last_video_time = time.monotonic()
        self.canvas.itemconfigure(self.message_item, text="HTTP 영상 연결 중")
        self.video_label.config(text="HTTP 영상 연결 중", fg=AMBER)
        thread = threading.Thread(target=self._video_loop, args=(url,), daemon=True)
        thread.start()

    def _video_loop(self, url):
        # 강의실 내부 장치로의 HTTP 요청은 프록시를 사용하지 않습니다.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while not self.stopped.is_set():
            try:
                with opener.open(url, timeout=2.0) as response:
                    if response.headers.get_content_type() != "image/jpeg":
                        raise ValueError("JPEG 응답이 아닙니다")
                    jpeg = response.read(3_000_000)
                if self.frames.full():
                    try:
                        self.frames.get_nowait()
                    except queue.Empty:
                        pass
                self.frames.put_nowait(jpeg)
                self.stopped.wait(0.30)
            except (OSError, ValueError) as error:
                self.stopped.wait(0.8)

    def _show_video(self, jpeg):
        try:
            with Image.open(io.BytesIO(jpeg)) as im:
                frame = im.convert("RGB")
            frame.thumbnail((660, 430), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(frame)
            self.canvas.itemconfigure(self.image_item, image=self.photo)
            self.canvas.itemconfigure(self.message_item, state="hidden")
            self.video_label.config(text="영상 수신 중", fg=GREEN)
            self.last_video_time = time.monotonic()
        except (OSError, ValueError):
            pass

    def _refresh(self):
        if self.stopped.is_set():
            return
        # MQTT 콜백 스레드가 넣은 데이터를 Tkinter 메인 스레드에서만 사용합니다.
        while self.events is not None:
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "a":
                self.show_a(data)
            elif kind == "b":
                self.show_b(data)
            elif kind == "mqtt":
                self.set_mqtt_status(data)

        try:
            latest = self.frames.get_nowait()
        except queue.Empty:
            latest = None
        if latest is not None:
            self._show_video(latest)

        if self.video_started and time.monotonic() - self.last_video_time > 3.0:
            self.photo = None
            self.canvas.itemconfigure(self.image_item, image="")
            self.canvas.itemconfigure(self.message_item,
                                      text="영상 미수신 / 확인 중", state="normal")
            self.video_label.config(text="영상 미수신", fg=AMBER)

        now = time.monotonic()
        if self.on_tick is not None and now >= self.next_tick:
            self.on_tick(self)  # 학생 코드의 check_timeout(view)를 호출
            self.next_tick = now + 1.0
        self.root.after(120, self._refresh)

    def run(self, events, on_tick=None):
        self.events = events
        self.on_tick = on_tick
        self.root.after(120, self._refresh)
        self.root.mainloop()

    def _close(self):
        self.stopped.set()
        self.root.destroy()
