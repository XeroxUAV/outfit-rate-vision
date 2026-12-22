from xerox_style_scan.inference.prompt import prompts_for
from xerox_style_scan.localization import text


def test_prompt_language_changes_with_selected_language() -> None:
    fa_system, fa_user = prompts_for("fa")
    en_system, en_user = prompts_for("en")
    assert "فارسی" in fa_system
    assert "English" in en_system
    assert "appearance_description" in en_user
    assert "appearance_description" in fa_user


def test_websocket_messages_are_localized() -> None:
    assert text("idle", "en").startswith("Stand")
    assert "کف دست" in text("idle", "fa")
