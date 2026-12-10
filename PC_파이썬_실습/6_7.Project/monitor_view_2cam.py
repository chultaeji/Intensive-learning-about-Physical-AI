# ======================================================================
# [프로젝트 목표] 설비가 이상할 때, 주변에 사람이 있는지 함께 확인한다.
#   A 보드: 진동으로 설비 상태 판단
#   B 보드: 정면 카메라로 사람 검출
#   C 보드: 측면 카메라로 B가 못 보는 옆·사각지대 확인
#   PC    : 세 보드의 값과 영상을 한 화면에 모아서 표시
# [이 파일의 역할] A 보드 상태와 B·C 카메라 영상을 한 화면에 나란히 보여 준다.
# ======================================================================
"""모니터링 화면 모듈 (카메라 2대 버전).

monitor_view.py(카메라 1대)를 확장한 버전입니다. 원본 monitor_view.py는 그대로 둡니다.

사용법:
    view = MonitorView2Cam()
    view.start_video("b", url_b)       # B 보드 영상
    view.start_video("c", url_c)       # C 보드 영상
    view.run(events, on_tick=None)

PC 코드의 MQTT 콜백은 Queue에 다음 형태로 넣습니다.
    ("a", dict)     A 보드: motion, status, temperature, humidity
    ("b", dict)     B 보드: person_count
    ("c", dict)     C 보드: person_count
    ("mqtt", str)   MQTT 연결 상태 문구
이 모듈은 Tkinter 메인 스레드에서만 Queue를 읽어 화면을 갱신합니다.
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
GREEN = "#067647"
RED = "#b42318"
AMBER = "#b54708"
FONT = "맑은 고딕"

VIDEO_W = 520
VIDEO_H = 390
# [설계 의도] 영상은 약 0.3초마다, 인원수(MQTT)는 약 1초마다 갱신된다.
# 주기가 달라서 영상 속 인원과 패널 숫자가 잠깐 다르게 보일 수 있다.
# 개선 방향: 두 값에 측정 시각을 함께 보내 같은 순간끼리 비교한다.
VIDEO_INTERVAL = 0.30   # 카메라마다 약 3 FPS로 snapshot 요청
VIDEO_TIMEOUT = 3.0     # 3초 이상 영상이 없으면 미수신 표시


def _measurement(value, unit):
    if value is None or isinstance(value, bool):
        return "-"
    try:
        return f"{float(value):.1f} {unit}"
    except (TypeError, ValueError):
        return "-"


def _label(parent, value, size=12, color=INK, bold=False, bg=CARD):
    return tk.Label(parent, text=value, fg=color, bg=bg,
                    font=(FONT, size, "bold" if bold else "normal"),
                    anchor="w")


def _card(parent):
    return tk.Frame(parent, bg=CARD, padx=16, pady=13,
                    highlightbackground="#dfe5f0", highlightthickness=1)


# [설계 의도] 카메라 1대의 인원수, 수신 상태, 영상을 패널 하나로 묶었다.
# 카메라를 늘릴 때 화면 코드를 복사하지 않고 패널만 하나 더 만들면 된다.
class CameraPanel:
    """카메라 보드 1대 = 카드 1개 (인원수 + 수신 상태 + HTTP 영상)."""

    def __init__(self, parent, title, stopped: threading.Event):
        self.stopped = stopped
        # 지난 화면을 쌓아 두면 영상이 점점 늦어지므로 가장 최신 1장만 남긴다.
        self.frames = queue.Queue(maxsize=1)   # 가장 최신 JPEG 1장만 보관
        self.last_video_time = 0.0
        self.photo = None
        self.video_started = False

        card = _card(parent)
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))

        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x")
        _label(head, title, 15, bold=True).pack(side="left")
        self.people_label = _label(head, "-", 20, bold=True)
        self.people_label.pack(side="right")
        _label(head, "검출 인원", 10, MUTED).pack(side="right", padx=(0, 8))

        self.online_label = _label(card, "수신 대기", 10, AMBER)
        self.online_label.pack(anchor="w", pady=(2, 0))
        self.video_label = _label(card, "영상 연결 전", 10, AMBER)
        self.video_label.pack(anchor="w", pady=(0, 10))

        self.canvas = tk.Canvas(card, width=VIDEO_W, height=VIDEO_H,
                                bg="#101828", highlightthickness=0)
        self.canvas.pack(anchor="center", expand=True)
        self.image_item = self.canvas.create_image(
            VIDEO_W // 2, VIDEO_H // 2, anchor="center")
        self.message_item = self.canvas.create_text(
            VIDEO_W // 2, VIDEO_H // 2, text="HTTP 영상 연결 전",
            fill="#d0d5dd", font=(FONT, 13))

    # ---------- MQTT 데이터 ----------
    def show_data(self, data):
        count = data.get("person_count")
        valid = type(count) is int and count >= 0
        self.people_label.config(text=f"{count}명" if valid else "-")
        self.online_label.config(text="수신 중", fg=GREEN)

    def set_online(self, online):
        self.online_label.config(
            text="수신 중" if online else "5초 이상 미수신",
            fg=GREEN if online else AMBER)
        # 값이 끊겼는데 마지막 인원수가 남아 있으면 현재 값으로 오해할 수 있다.
        # 그래서 '0명'으로 바꾸지 않고 숫자를 지운다. (0명 = 못 찾음, '-' = 모름)
        if not online:
            self.people_label.config(text="-")

    # ---------- HTTP 영상 ----------
    def start_video(self, url):
        if self.video_started:
            return
        self.video_started = True
        self.last_video_time = time.monotonic()
        self.canvas.itemconfigure(self.message_item, text="HTTP 영상 연결 중")
        self.video_label.config(text="HTTP 영상 연결 중", fg=AMBER)
        # 영상 요청이 느려져도 화면이 멈추지 않도록 별도 스레드에서 받는다.
        # 카메라마다 스레드가 따로라서 한쪽이 끊겨도 다른 쪽 영상은 계속 나온다.
        threading.Thread(target=self._video_loop, args=(url,), daemon=True).start()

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
                self.stopped.wait(VIDEO_INTERVAL)
            except (OSError, ValueError):
                self.stopped.wait(0.8)

    def _show_video(self, jpeg):
        try:
            with Image.open(io.BytesIO(jpeg)) as im:
                frame = im.convert("RGB")
            frame.thumbnail((VIDEO_W, VIDEO_H), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(frame)
            self.canvas.itemconfigure(self.image_item, image=self.photo)
            self.canvas.itemconfigure(self.message_item, state="hidden")
            self.video_label.config(text="영상 수신 중", fg=GREEN)
            self.last_video_time = time.monotonic()
        except (OSError, ValueError):
            pass

    def refresh_video(self):
        """Tkinter 메인 스레드에서 호출: 최신 프레임 표시 + 영상 타임아웃 처리."""
        try:
            latest = self.frames.get_nowait()
        except queue.Empty:
            latest = None
        if latest is not None:
            self._show_video(latest)

        if self.video_started and time.monotonic() - self.last_video_time > VIDEO_TIMEOUT:
            self.photo = None
            self.canvas.itemconfigure(self.image_item, image="")
            self.canvas.itemconfigure(self.message_item,
                                      text="영상 미수신 / 확인 중", state="normal")
            self.video_label.config(text="영상 미수신", fg=AMBER)


class MonitorView2Cam:
    """A 보드(센서) 1대 + 카메라 보드 2대(B, C) 모니터링 화면."""

    # B는 정면, C는 측면을 본다. 나란히 놓아 한쪽이 놓친 사람을 바로 비교한다.
    CAMERA_TITLES = {
        "b": "B 보드 | 비전 AI",
        "c": "C 보드 | 비전 AI",
    }

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Physical AI | A/B/C 보드 모니터링")
        self.root.geometry("1480x700")
        self.root.minsize(1400, 660)
        self.root.configure(bg=BG)

        self.events = None
        self.on_tick = None
        self.next_tick = time.monotonic() + 1.0
        self.stopped = threading.Event()
        self.cameras: dict[str, CameraPanel] = {}
        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _build_layout(self):
        top = tk.Frame(self.root, bg=BG, padx=24, pady=15)
        top.pack(fill="x")
        _label(top, "Physical AI  |  통합 모니터링 (카메라 2대)", 20,
               bold=True, bg=BG).pack(anchor="w")
        self.mqtt_label = _label(top, "MQTT: 연결 대기", 11, AMBER, bg=BG)
        self.mqtt_label.pack(anchor="w", pady=(5, 0))

        body = tk.Frame(self.root, bg=BG, padx=20)
        body.pack(fill="both", expand=True)

        # 왼쪽: A 보드 (동작 분류 + 온습도)
        left = tk.Frame(body, bg=BG, width=300)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        a_card = _card(left)
        a_card.pack(fill="x")
        _label(a_card, "A 보드 | 센서 AI", 15, bold=True).pack(anchor="w")
        self.a_online = _label(a_card, "수신 대기", 10, AMBER)
        self.a_online.pack(anchor="w", pady=(5, 10))
        _label(a_card, "동작 분류", 10, MUTED).pack(anchor="w")
        self.motion_label = _label(a_card, "-", 19, bold=True)
        self.motion_label.pack(anchor="w", pady=(0, 9))
        _label(a_card, "설비 상태", 10, MUTED).pack(anchor="w")
        self.state_label = _label(a_card, "-", 15, bold=True)
        self.state_label.pack(anchor="w", pady=(0, 9))
        self.temp_label = _label(a_card, "온도: -", 13)
        self.temp_label.pack(anchor="w", pady=(0, 4))
        self.humi_label = _label(a_card, "습도: -", 13)
        self.humi_label.pack(anchor="w")

        # 오른쪽: 카메라 보드 2대를 나란히 배치
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        for board, title in self.CAMERA_TITLES.items():
            self.cameras[board] = CameraPanel(right, title, self.stopped)

        _label(self.root,
               "MQTT 수신 → JSON 분석 → 최신값 저장 → 화면 표시 → 영상 2대 → 미수신 처리",
               10, MUTED, bg=BG).pack(anchor="w", padx=24, pady=(10, 12))

    # ---------- 외부(학생 코드)에서 사용하는 함수 ----------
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

    def show_camera(self, board, data):
        self.cameras[board].show_data(data)

    def set_board_online(self, board, online):
        if board in self.cameras:
            self.cameras[board].set_online(online)
            return
        # A 보드
        self.a_online.config(text="수신 중" if online else "5초 이상 미수신",
                             fg=GREEN if online else AMBER)
        if not online:
            self.motion_label.config(text="-")
            self.state_label.config(text="-", fg=INK)
            self.temp_label.config(text="온도: -")
            self.humi_label.config(text="습도: -")

    def start_video(self, board, url):
        """board: "b" 또는 "c". HTTP 영상 수신은 백그라운드에서 처리합니다."""
        self.cameras[board].start_video(url)

    # ---------- 내부 갱신 루프 ----------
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
            elif kind in self.cameras:
                self.show_camera(kind, data)
            elif kind == "mqtt":
                self.set_mqtt_status(data)

        for camera in self.cameras.values():
            camera.refresh_video()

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
