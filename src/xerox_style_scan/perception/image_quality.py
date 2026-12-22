from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Quality:
    acceptable: bool
    reason: str
    sharpness: float
    brightness: float


def assess_image(image: np.ndarray) -> Quality:
    if image.size == 0 or image.ndim != 3:
        return Quality(False, "تصویری از دوربین دریافت نشد.", 0, 0)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    bright = float(gray.mean())
    if gray.std() < 8:
        return Quality(
            False,
            "کادر خالی یا پوشیده به نظر می‌رسد؛ لطفاً دوباره روبه‌روی دوربین بایستید.",
            sharp,
            bright,
        )
    if bright < 35:
        return Quality(False, "نور تصویر خیلی کم است؛ کمی به سمت نور بایستید.", sharp, bright)
    if sharp < 18:
        return Quality(False, "تصویر کمی تار است؛ لحظه‌ای ثابت بایستید.", sharp, bright)
    return Quality(True, "", sharp, bright)
