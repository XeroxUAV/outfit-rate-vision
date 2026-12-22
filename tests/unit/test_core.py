from xerox_style_scan.core import Criteria, State, StyleResult, score
from xerox_style_scan.perception.state_machine import GestureStateMachine


def test_weighted_score_is_backend_computed() -> None:
    criteria = Criteria(
        color_harmony_score=80,
        coordination_score=90,
        layering_details_score=70,
        creativity_score=60,
        intentionality_score=100,
    )
    assert score(criteria) == 80


def test_three_seconds_triggers_once_until_release() -> None:
    machine = GestureStateMachine(3, 0.25)
    assert machine.update(True, 10).state == State.HAND_DETECTED
    assert not machine.update(True, 12.99).trigger_capture
    assert machine.update(True, 13).trigger_capture
    assert not machine.update(True, 15).trigger_capture
    machine.update(False, 15.3)
    assert machine.update(True, 16).state == State.HAND_DETECTED


def test_short_jitter_does_not_reset_timer() -> None:
    machine = GestureStateMachine(3, 0.25)
    machine.update(True, 0)
    machine.update(False, 0.1)
    assert machine.update(True, 0.2).progress > 0.05


def test_score_not_accepted_from_model() -> None:
    raw = {
        "needs_retake": False,
        "retake_reason": None,
        "style_name": "سبک شهری",
        "color_harmony_score": 100,
        "coordination_score": 100,
        "layering_details_score": 100,
        "creativity_score": 100,
        "intentionality_score": 100,
        "visible_items": ["پیراهن"],
        "best_features": ["ترکیب رنگ"],
        "appearance_description": "عینک دارد.",
        "clothing_description": "پیراهن تیره.",
        "style_analysis": "هماهنگ است.",
        "compliment": "انتخابت خوبه.",
        "improvement_tip": "یک اکسسوری ساده اضافه کن.",
        "drone_joke": "پرواز عالی!",
        "confidence": 0.8,
        "final_score": 2,
    }
    assert StyleResult.model_validate(raw).final_score == 100


def test_retake_has_no_synthetic_score() -> None:
    r = StyleResult.model_validate(
        {
            "needs_retake": True,
            "retake_reason": "لباس دیده نمی‌شود",
            "style_name": "نامشخص",
            "color_harmony_score": 0,
            "coordination_score": 0,
            "layering_details_score": 0,
            "creativity_score": 0,
            "intentionality_score": 0,
            "visible_items": [],
            "best_features": [],
            "appearance_description": "",
            "clothing_description": "",
            "style_analysis": "",
            "compliment": "",
            "improvement_tip": "",
            "drone_joke": "",
            "confidence": 0.1,
        }
    )
    assert r.final_score is None
