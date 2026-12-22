from __future__ import annotations

import base64
import json
import logging
import re
import time

import httpx
import numpy as np

from xerox_style_scan.core import Config, StyleResult
from xerox_style_scan.inference.prompt import SYSTEM_PROMPT, USER_PROMPT

log = logging.getLogger(__name__)


class ModelUnavailable(RuntimeError):
    pass


class LocalVLM:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.client = httpx.AsyncClient(timeout=config.model_timeout_seconds)
        self.model_id: str | None = None

    async def status(self) -> dict[str, str | bool | None]:
        try:
            health = await self.client.get(self.config.llama_health_url)
            models = await self.client.get(f"{self.config.llama_base_url.rstrip('/')}/models")
            health.raise_for_status()
            models.raise_for_status()
            entries = models.json().get("data", [])
            if not entries:
                return {"online": False, "model": None, "message": "مدل هنوز بارگذاری نشده است."}
            self.model_id = str(entries[0]["id"])
            return {"online": True, "model": self.model_id, "message": "مدل محلی آماده است."}
        except (httpx.HTTPError, ValueError, KeyError):
            return {
                "online": False,
                "model": None,
                "message": "سرور مدل محلی در دسترس نیست؛ start-vlm-server.ps1 را اجرا کنید.",
            }

    async def analyze(self, image: np.ndarray) -> StyleResult:
        status = await self.status()
        if not status["online"] or not self.model_id:
            raise ModelUnavailable(str(status["message"]))
        ok, encoded = __import__("cv2").imencode(".jpg", image, [1, 92])
        if not ok:
            raise ModelUnavailable("آماده‌سازی تصویر ناموفق بود.")
        data_url = "data:image/jpeg;base64," + base64.b64encode(encoded.tobytes()).decode("ascii")
        payload: dict[str, object] = {
            "model": self.model_id,
            "temperature": 0.55,
            "max_tokens": 700,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": USER_PROMPT},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
        }
        started = time.perf_counter()
        try:
            response = await self.client.post(
                f"{self.config.llama_base_url.rstrip('/')}/chat/completions", json=payload
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            log.info("Local VLM inference completed in %.2fs", time.perf_counter() - started)
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise ModelUnavailable(f"درخواست تحلیل از مدل محلی ناموفق بود: {exc}") from exc
        return await self._validate_or_repair(str(content), data_url)

    async def _validate_or_repair(self, content: str, data_url: str) -> StyleResult:
        try:
            return StyleResult.model_validate_json(_extract_json(content))
        except Exception as first:
            repair = {
                "model": self.model_id,
                "temperature": 0,
                "max_tokens": 700,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": USER_PROMPT
                                + "\nJSON قبلی نامعتبر بود؛ آن را با توجه به تصویر اصلاح کن.",
                            },
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    },
                ],
            }
            try:
                response = await self.client.post(
                    f"{self.config.llama_base_url.rstrip('/')}/chat/completions", json=repair
                )
                response.raise_for_status()
                return StyleResult.model_validate_json(
                    _extract_json(response.json()["choices"][0]["message"]["content"])
                )
            except Exception:
                raise ModelUnavailable(
                    "مدل خروجی قابل اعتبارسنجی نداد؛ لطفاً دوباره تلاش کنید."
                ) from first


def _extract_json(text: str) -> str:
    clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    start, end = clean.find("{"), clean.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object")
    return json.dumps(json.loads(clean[start : end + 1]), ensure_ascii=False)
