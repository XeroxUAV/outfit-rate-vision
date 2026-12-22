# XEROX STYLE SCAN

A local-first bilingual exhibition kiosk for XeroxUAV. The camera and gesture recognizer run locally; the selected language (`fa` or `en`) is sent to the local vision model, which is instructed to return its response in that language. Scores are calculated and validated by the backend, not translated or changed by a second service.

## Run on Windows

1. Install Astral `uv` and Python 3.12.
2. Extract the project and open PowerShell in its folder.
3. Run `uv sync`.
4. Put the MediaPipe asset at `assets\gesture_recognizer.task`.
5. Start the existing local llama.cpp server in a separate PowerShell window.
6. Run `Copy-Item .env.example .env` once, then ` .\start-app.ps1`.
7. Open `http://127.0.0.1:8000`. Use the `EN` / `فارسی` button in the header to switch language; preference is stored in this browser.

See [Persian Windows setup](README.fa.md) for detailed, copy-paste instructions. The application supports on-screen English and Persian; analysis output language follows the selected interface language. Face descriptions are limited to neutral, visible details, not identity or attractiveness judgments. Images are not saved.
