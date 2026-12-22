from __future__ import annotations

import base64
import json
import logging
import re
import time

import httpx
import numpy as np

from xerox_style_scan.core import Config, StyleResult
from xerox_style_scan.inference.prompt import Language, prompts_for

log = logging.getLogger(__name__)


class ModelUnavailable(RuntimeError):
    pass


class LocalVLM:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.client = httpx.AsyncClient(timeout=config.model_timeout_seconds)
        self.model_id: str | None = None

    async def status(self, language: Language = "fa") -> dict[str, str | bool | None]:
        try:
            health = await self.client.get(self.config.llama_health_url)
            models = await self.client.get(f"{self.config.llama_base_url.rstrip('/')}/models")
            health.raise_for_status()
            models.raise_for_status()
            entries = models.json().get("data", [])
            if not entries:
                return {
                    "online": False,
                    "model": None,
                    "message": "Model is still loading."
                    if language == "en"
                    else "مدل هنوز بارگذاری نشده است.",
                }
            self.model_id = str(entries[0]["id"])
            return {
                "online": True,
                "model": self.model_id,
                "message": "Local model ready." if language == "en" else "مدل محلی آماده است.",
            }
        except (httpx.HTTPError, ValueError, KeyError):
            return {
                "online": False,
                "model": None,
                "message": "Local model is offline. Start start-vlm-server.ps1."
                if language == "en"
                else "سرور مدل محلی در دسترس نیست؛ start-vlm-server.ps1 را اجرا کنید.",
            }

    async def analyze(self, image: np.ndarray, language: Language = "fa") -> StyleResult:
        status = await self.status(language)
        if not status["online"] or not self.model_id:
            raise ModelUnavailable(str(status["message"]))
        ok, encoded = __import__("cv2").imencode(".jpg", image, [1, 92])
        if not ok:
            raise ModelUnavailable(
                "Image preparation failed." if language == "en" else "آماده‌سازی تصویر ناموفق بود."
            )
        data_url = "data:image/jpeg;base64," + base64.b64encode(encoded.tobytes()).decode("ascii")
        system_prompt, user_prompt = prompts_for(language)
        payload: dict[str, object] = {
            "model": self.model_id,
            "temperature": 0.72,
            "max_tokens": 950,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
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
            raise ModelUnavailable(
                f"Local model request failed: {exc}"
                if language == "en"
                else f"درخواست تحلیل از مدل محلی ناموفق بود: {exc}"
            ) from exc
        return await self._validate_or_repair(str(content), data_url, language)

    async def _validate_or_repair(
        self, content: str, data_url: str, language: Language
    ) -> StyleResult:
        system_prompt, user_prompt = prompts_for(language)
        try:
            return StyleResult.model_validate_json(_extract_json(content))
        except Exception as first:
            repair = {
                "model": self.model_id,
                "temperature": 0,
                "max_tokens": 950,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": user_prompt
                                + (
                                    "\nPrevious JSON was invalid; repair it using the image."
                                    if language == "en"
                                    else "\nJSON قبلی نامعتبر بود؛ با توجه به تصویر اصلاحش کن."
                                ),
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
                    "The model returned an invalid response. Please try again."
                    if language == "en"
                    else "مدل خروجی قابل اعتبارسنجی نداد؛ لطفاً دوباره تلاش کنید."
                ) from first


def _extract_json(text: str) -> str:
    clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    start, end = clean.find("{"), clean.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object")
    return json.dumps(json.loads(clean[start : end + 1]), ensure_ascii=False)
