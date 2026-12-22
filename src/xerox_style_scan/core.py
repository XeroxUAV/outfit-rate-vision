from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    camera_index: int = 0
    camera_width: int = 1280
    camera_height: int = 720
    camera_fps: int = 30
    gesture_hold_seconds: float = 3.0
    open_palm_threshold: float = 0.65
    gesture_grace_seconds: float = 0.25
    llama_base_url: str = "http://127.0.0.1:8080/v1"
    llama_health_url: str = "http://127.0.0.1:8080/health"
    model_timeout_seconds: float = 60.0
    result_display_seconds: float = 18.0
    mirror_preview: bool = True
    store_images: bool = False
    interaction_center_min_x: float = 0.18
    interaction_center_max_x: float = 0.82
    interaction_center_min_y: float = 0.08
    interaction_center_max_y: float = 0.96
    gesture_model_path: str = "assets/gesture_recognizer.task"


class State(StrEnum):
    IDLE = "IDLE"
    HAND_DETECTED = "HAND_DETECTED"
    HOLDING = "HOLDING"
    CAPTURE_PENDING = "CAPTURE_PENDING"
    ANALYZING = "ANALYZING"
    RESULT_READY = "RESULT_READY"
    COOLDOWN = "COOLDOWN"
    ERROR = "ERROR"


class Criteria(BaseModel):
    color_harmony_score: int = Field(ge=0, le=100)
    coordination_score: int = Field(ge=0, le=100)
    layering_details_score: int = Field(ge=0, le=100)
    creativity_score: int = Field(ge=0, le=100)
    intentionality_score: int = Field(ge=0, le=100)


class StyleResult(Criteria):
    needs_retake: bool
    retake_reason: str | None = None
    style_name: str = Field(min_length=2, max_length=80)
    visible_items: list[str] = Field(max_length=12)
    best_features: list[str] = Field(max_length=3)
    appearance_description: str = Field(max_length=240)
    clothing_description: str = Field(max_length=300)
    style_analysis: str = Field(max_length=500)
    compliment: str = Field(max_length=240)
    improvement_tip: str = Field(max_length=240)
    drone_joke: str = Field(max_length=240)
    confidence: float = Field(ge=0, le=1)
    final_score: int | None = None

    @model_validator(mode="after")
    def score_only_if_visible(self) -> StyleResult:
        if self.needs_retake:
            self.final_score = None
        else:
            self.final_score = score(self)
        return self


def score(c: Criteria) -> int:
    return round(
        c.color_harmony_score * 0.25
        + c.coordination_score * 0.30
        + c.layering_details_score * 0.20
        + c.creativity_score * 0.15
        + c.intentionality_score * 0.10
    )


class RecognitionInfo(BaseModel):
    detected: bool
    label: str
    confidence: float = Field(ge=0, le=1)
    hands: int = Field(ge=0)


class GestureEvent(BaseModel):
    state: State
    progress: float = Field(ge=0, le=1)
    remaining: float = Field(ge=0)
    message: str
    recognition: RecognitionInfo | None = None
    event: Literal["state", "analyze"] = "state"
