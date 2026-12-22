from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.components.processors.classifier_options import ClassifierOptions


@dataclass(frozen=True)
class GestureObservation:
    recognized: bool
    label: str
    confidence: float
    landmarks: tuple[tuple[float, float], ...]
    center: tuple[float, float] | None
    hand_count: int


class GestureDetector:
    """Stateful MediaPipe Tasks video recognizer with inspectable live observations."""

    _CONNECTIONS = (
        (0, 1),
        (1, 2),
        (2, 3),
        (3, 4),
        (0, 5),
        (5, 6),
        (6, 7),
        (7, 8),
        (5, 9),
        (9, 10),
        (10, 11),
        (11, 12),
        (9, 13),
        (13, 14),
        (14, 15),
        (15, 16),
        (13, 17),
        (17, 18),
        (18, 19),
        (19, 20),
        (0, 17),
    )

    def __init__(self, model_path: str, threshold: float) -> None:
        self.threshold = threshold
        self.recognizer = None
        self.error = ""
        self._last_timestamp_ms = 0
        path = Path(model_path)
        if not path.exists():
            self.error = f"فایل مدل ژست موجود نیست: {path}"
            return
        try:
            options = vision.GestureRecognizerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=str(path)),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=0.45,
                min_hand_presence_confidence=0.45,
                min_tracking_confidence=0.45,
                canned_gesture_classifier_options=ClassifierOptions(score_threshold=0.0),
            )
            self.recognizer = vision.GestureRecognizer.create_from_options(options)
        except Exception as exc:
            self.error = f"راه‌اندازی تشخیص ژست ناموفق بود: {exc}"

    def detect(self, bgr: np.ndarray) -> GestureObservation:
        if self.recognizer is None:
            return GestureObservation(False, "NO MODEL", 0.0, (), None, 0)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp = max(int(time.monotonic() * 1000), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp
        result = self.recognizer.recognize_for_video(mp_image, timestamp)
        hand_count = len(result.hand_landmarks)
        best: GestureObservation | None = None
        for index, points in enumerate(result.hand_landmarks):
            categories = result.gestures[index] if index < len(result.gestures) else []
            top = max(categories, key=lambda item: item.score, default=None)
            label = top.category_name if top else "HAND"
            confidence = float(top.score) if top else 0.0
            center_x = sum(point.x for point in points) / len(points)
            center_y = sum(point.y for point in points) / len(points)
            coords = tuple((float(point.x), float(point.y)) for point in points)
            in_zone = 0.12 <= center_x <= 0.88 and 0.05 <= center_y <= 0.98
            is_open = label == "Open_Palm" and confidence >= self.threshold and in_zone
            candidate = GestureObservation(
                is_open, label, confidence, coords, (center_x, center_y), hand_count
            )
            if best is None or confidence > best.confidence:
                best = candidate
        return best or GestureObservation(False, "NO HAND", 0.0, (), None, 0)

    def draw_debug(self, frame: np.ndarray, observation: GestureObservation) -> np.ndarray:
        """Draw recognition feedback only on display frames; never on inference input."""
        output = frame.copy()
        height, width = output.shape[:2]
        x1, x2 = int(width * 0.12), int(width * 0.88)
        y1, y2 = int(height * 0.05), int(height * 0.98)
        color = (68, 225, 161) if observation.recognized else (60, 190, 225)
        cv2.rectangle(output, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)
        if observation.landmarks:
            pts = [(int(x * width), int(y * height)) for x, y in observation.landmarks]
            for start, end in self._CONNECTIONS:
                cv2.line(output, pts[start], pts[end], color, 3, cv2.LINE_AA)
            for point in pts:
                cv2.circle(output, point, 4, (240, 250, 255), -1, cv2.LINE_AA)
            x_min, x_max = min(p[0] for p in pts), max(p[0] for p in pts)
            y_min, y_max = min(p[1] for p in pts), max(p[1] for p in pts)
            cv2.rectangle(output, (x_min - 12, y_min - 12), (x_max + 12, y_max + 12), color, 2)
        label = observation.label.replace("_", " ")
        if observation.hand_count > 1:
            label += f"  ·  {observation.hand_count} HANDS"
        label += f"  ·  {observation.confidence:.0%}"
        cv2.rectangle(
            output, (x1, max(0, y1 - 34)), (min(width - 1, x1 + 330), y1), (8, 22, 34), -1
        )
        cv2.putText(
            output,
            label[:42],
            (x1 + 10, y1 - 11),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            color,
            2,
            cv2.LINE_AA,
        )
        return output
