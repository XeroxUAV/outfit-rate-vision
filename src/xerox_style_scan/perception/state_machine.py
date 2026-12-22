from __future__ import annotations

from dataclasses import dataclass

from xerox_style_scan.core import State


@dataclass(frozen=True)
class Transition:
    state: State
    progress: float
    remaining: float
    trigger_capture: bool = False


class GestureStateMachine:
    """Monotonic, jitter-tolerant hold detector with release-to-rearm behavior."""

    def __init__(self, hold_seconds: float = 3.0, grace_seconds: float = 0.25) -> None:
        self.hold_seconds = hold_seconds
        self.grace_seconds = grace_seconds
        self.started_at: float | None = None
        self.last_seen: float | None = None
        self.armed = True
        self.triggered = False

    def update(self, detected: bool, now: float) -> Transition:
        if not detected:
            if self.last_seen is not None and now - self.last_seen > self.grace_seconds:
                self.started_at = None
                if self.triggered:
                    self.armed = True
                    self.triggered = False
                return Transition(
                    State.IDLE if self.armed else State.COOLDOWN, 0, self.hold_seconds
                )
            if self.started_at is not None:
                elapsed = max(0.0, (self.last_seen or now) - self.started_at)
                return Transition(
                    State.HOLDING,
                    min(elapsed / self.hold_seconds, 1),
                    max(0, self.hold_seconds - elapsed),
                )
            return Transition(State.IDLE if self.armed else State.COOLDOWN, 0, self.hold_seconds)

        self.last_seen = now
        if not self.armed:
            return Transition(State.COOLDOWN, 0, self.hold_seconds)
        if self.started_at is None:
            self.started_at = now
            return Transition(State.HAND_DETECTED, 0, self.hold_seconds)
        elapsed = now - self.started_at
        if elapsed >= self.hold_seconds and not self.triggered:
            self.triggered = True
            self.armed = False
            return Transition(State.CAPTURE_PENDING, 1, 0, True)
        return Transition(
            State.HOLDING, min(elapsed / self.hold_seconds, 1), max(0, self.hold_seconds - elapsed)
        )
