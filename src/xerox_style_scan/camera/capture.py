from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class CameraFrame:
    image: np.ndarray
    captured_at: float


class Camera:
    def __init__(self, index: int, width: int, height: int, fps: int) -> None:
        self.index, self.width, self.height, self.fps = index, width, height, fps
        self._frame: CameraFrame | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.connected = False
        self.error = ""

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="camera-capture", daemon=True)
        self._thread.start()

    def latest(self) -> CameraFrame | None:
        with self._lock:
            return self._frame

    def close(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        cap: cv2.VideoCapture | None = None
        while not self._stop.is_set():
            if cap is None or not cap.isOpened():
                cap = cv2.VideoCapture(
                    self.index, cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
                )
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                cap.set(cv2.CAP_PROP_FPS, self.fps)
                self.connected = cap.isOpened()
                if not self.connected:
                    self.error = "دوربین پیدا نشد یا توسط برنامه دیگری استفاده می‌شود."
                    time.sleep(1)
                    continue
            ok, image = cap.read()
            if ok and image is not None:
                with self._lock:
                    self._frame = CameraFrame(image, time.monotonic())
                self.connected, self.error = True, ""
            else:
                self.connected, self.error = False, "دریافت فریم از دوربین ناموفق بود؛ تلاش مجدد…"
                cap.release()
                cap = None
        if cap:
            cap.release()
