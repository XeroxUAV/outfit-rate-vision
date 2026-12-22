from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager

import cv2
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from xerox_style_scan.camera.capture import Camera
from xerox_style_scan.core import Config, GestureEvent, RecognitionInfo, State
from xerox_style_scan.inference.llama_client import LocalVLM, ModelUnavailable
from xerox_style_scan.localization import Language, text
from xerox_style_scan.perception.gesture_detector import GestureDetector
from xerox_style_scan.perception.image_quality import assess_image
from xerox_style_scan.perception.state_machine import GestureStateMachine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
config = Config()
camera = Camera(config.camera_index, config.camera_width, config.camera_height, config.camera_fps)
vlm = LocalVLM(config)
detector = GestureDetector(config.gesture_model_path, config.open_palm_threshold)


@asynccontextmanager
async def lifespan(_: FastAPI):
    camera.start()
    yield
    camera.close()
    await vlm.client.aclose()


app = FastAPI(title="XEROX STYLE SCAN", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def home() -> FileResponse:
    return FileResponse("static/index.html")


@app.get("/api/status")
async def status(lang: Language = "fa") -> dict[str, object]:
    model = await vlm.status(lang)
    return {
        "camera": camera.connected,
        "camera_error": (
            camera.error
            if lang == "fa"
            else ("Camera unavailable or busy." if not camera.connected else "")
        ),
        "model": model,
        "gesture_ready": detector.recognizer is not None,
        "gesture_error": (
            detector.error
            if lang == "fa"
            else (
                "Gesture model is missing or failed to load." if detector.recognizer is None else ""
            )
        ),
        "privacy": (
            "تصاویر ذخیره نمی‌شوند و فقط به مدل محلی ارسال می‌شوند."
            if lang == "fa"
            else "Images are not saved and are processed only by the local model."
        ),
    }


@app.websocket("/ws")
async def websocket(websocket: WebSocket, lang: Language = "fa") -> None:
    await websocket.accept()
    machine = GestureStateMachine(config.gesture_hold_seconds, config.gesture_grace_seconds)
    result_ready_until = 0.0
    analysis_task: asyncio.Task[bool] | None = None
    observation = None
    try:
        while True:
            tick = time.monotonic()
            frame = camera.latest()
            if frame is not None:
                image = frame.image
                if result_ready_until and tick >= result_ready_until:
                    result_ready_until = 0
                    await websocket.send_json(
                        GestureEvent(
                            state=State.IDLE, progress=0, remaining=3, message=text("next", lang)
                        ).model_dump()
                    )
                if analysis_task is not None and analysis_task.done() and result_ready_until == 0:
                    completed_task = analysis_task
                    analysis_task = None  # Consume once; otherwise a completed task rearms forever.
                    try:
                        show_result = completed_task.result()
                    except Exception:
                        logging.exception("Analysis task failed unexpectedly")
                        show_result = False
                    if show_result:
                        result_ready_until = time.monotonic() + config.result_display_seconds
                if not result_ready_until and (analysis_task is None or analysis_task.done()):
                    observation = await asyncio.to_thread(detector.detect, image)
                    transition = machine.update(observation.recognized, tick)
                    if transition.trigger_capture:
                        await websocket.send_json(
                            GestureEvent(
                                state=State.CAPTURE_PENDING,
                                progress=1,
                                remaining=0,
                                message=text("capture", lang),
                            ).model_dump()
                        )
                        analysis_task = asyncio.create_task(
                            _wait_capture_and_analyze(websocket, machine, lang)
                        )
                    else:
                        state = transition.state
                        msg = {
                            State.IDLE: text("idle", lang),
                            State.HAND_DETECTED: text("hand", lang),
                            State.HOLDING: text("holding", lang),
                            State.COOLDOWN: text("cooldown", lang),
                        }.get(state, "Ready to scan." if lang == "en" else "آماده اسکن")
                        await websocket.send_json(
                            GestureEvent(
                                state=state,
                                progress=transition.progress,
                                remaining=transition.remaining,
                                message=msg,
                                recognition=RecognitionInfo(
                                    detected=observation.recognized,
                                    label=observation.label,
                                    confidence=observation.confidence,
                                    hands=observation.hand_count,
                                ),
                            ).model_dump()
                        )
                # Draw debug on preview copy only; VLM receives unmodified pixels.
                shown = detector.draw_debug(image, observation) if observation else image
                shown = cv2.flip(shown, 1) if config.mirror_preview else shown
                ok, jpg = cv2.imencode(".jpg", shown, [cv2.IMWRITE_JPEG_QUALITY, 82])
                if ok:
                    await websocket.send_bytes(jpg.tobytes())
            else:
                await websocket.send_json(
                    GestureEvent(
                        state=State.ERROR,
                        progress=0,
                        remaining=3,
                        message=(
                            camera.error
                            if lang == "fa" and camera.error
                            else (
                                "Camera unavailable or busy."
                                if lang == "en"
                                else text("camera_wait", lang)
                            )
                        ),
                    ).model_dump()
                )
            await asyncio.sleep(max(0.01, 1 / 12 - (time.monotonic() - tick)))
    except WebSocketDisconnect:
        if analysis_task and not analysis_task.done():
            analysis_task.cancel()


async def _wait_capture_and_analyze(
    websocket: WebSocket, machine: GestureStateMachine, lang: Language
) -> bool:
    # Wait for gesture release (grace window), then allow settling; pick latest sharp usable frame.
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        frame = camera.latest()
        if (
            frame is not None
            and not (await asyncio.to_thread(detector.detect, frame.image)).recognized
        ):
            break
        await asyncio.sleep(0.08)
    await asyncio.sleep(0.65)
    frame = camera.latest()
    if frame is None:
        await websocket.send_json(
            {"state": State.ERROR, "message": text("camera_frame_error", lang)}
        )
        return False
    quality = assess_image(frame.image)
    if not quality.acceptable:
        await websocket.send_json(
            {
                "state": State.ERROR,
                "message": text("quality_error", lang) if lang == "en" else quality.reason,
            }
        )
        return False
    await websocket.send_json(
        GestureEvent(
            state=State.ANALYZING, progress=0, remaining=0, message=text("analyzing", lang)
        ).model_dump()
    )
    try:
        # Thread keeps the async loop and preview responsive while HTTP inference waits.
        result = await vlm.analyze(frame.image, lang)
        payload = {
            "state": State.RESULT_READY,
            "result": result.model_dump(),
            "message": text("complete", lang),
        }
        await websocket.send_json(payload)
        return not result.needs_retake
    except ModelUnavailable as exc:
        await websocket.send_json({"state": State.ERROR, "message": str(exc)})
        return False
    except Exception:
        logging.exception("Unexpected session analysis error")
        await websocket.send_json(
            {
                "state": State.ERROR,
                "message": text("generic_error", lang),
            }
        )
        return False
