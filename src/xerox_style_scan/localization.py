from __future__ import annotations

from typing import Literal

Language = Literal["fa", "en"]

TEXT: dict[str, dict[Language, str]] = {
    "idle": {
        "fa": "جلوی دوربین بایست و کف دستت رو ۳ ثانیه باز نگه دار.",
        "en": "Stand in front of the camera and hold up an open palm for 3 seconds.",
    },
    "hand": {"fa": "کف دستت رو نگه دار!", "en": "Hold your open palm steady!"},
    "holding": {"fa": "عالیه، همین‌طور نگه دار!", "en": "Nice! Keep holding it steady."},
    "capture": {
        "fa": "عالیه! دستت رو پایین بیار تا استایلت رو بررسی کنیم.",
        "en": "Great! Lower your hand so we can scan your style.",
    },
    "cooldown": {
        "fa": "اسکن شد؛ دستت رو پایین بیار تا نفر بعدی شروع کنه.",
        "en": "Scan complete. Lower your hand to let the next person go.",
    },
    "next": {"fa": "نفر بعدی، آماده‌ای؟", "en": "Next up—ready for your style scan?"},
    "analyzing": {"fa": "در حال تحلیل محلی استایل…", "en": "Your local AI style scan is underway…"},
    "complete": {
        "fa": "اسکن کامل شد! آماده پرواز باش!",
        "en": "Style scan complete. Ready for takeoff!",
    },
    "camera_wait": {"fa": "در انتظار اتصال دوربین…", "en": "Waiting for the camera…"},
    "camera_frame_error": {
        "fa": "دوربین فریمی دریافت نکرد.",
        "en": "The camera did not provide a frame.",
    },
    "generic_error": {
        "fa": "تحلیل متوقف شد؛ دستت را پایین بیاور و دوباره تلاش کن.",
        "en": "The scan stopped. Lower your hand and try again.",
    },
    "quality_error": {
        "fa": "تصویر برای تحلیل مناسب نیست؛ کمی ثابت بایست و دوباره تلاش کن.",
        "en": "The image was not clear enough. Hold still and try again.",
    },
}


def text(key: str, language: Language) -> str:
    return TEXT[key][language]
