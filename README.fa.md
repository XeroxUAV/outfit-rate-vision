# XEROX STYLE SCAN

کiosk تعاملی دوزبانه‌ی محلی XeroxUAV برای نمایش زنده، تشخیص کف دست باز، تحلیل پوشش و ویژگی‌های ظاهریِ قابل مشاهده با Qwen3-VL محلی و امتیازدهی سمت سرور. با دکمه‌ی EN/فارسی در سربرگ زبان را عوض کنید؛ متن خروجی تحلیل هم به همان زبان درخواست می‌شود و انتخاب در مرورگر ذخیره می‌ماند. پردازش تصویر و ژست روی همین رایانه است؛ تصاویر روی دیسک ذخیره نمی‌شوند و به سرویس ابری فرستاده نمی‌شوند.

> **وضعیت این نسخه:** پروژه در محیط لینوکسی خالی Agent ساخته و تست واحد/Mock شده است. سخت‌افزار Windows، وب‌کم واقعی، فایل‌های نصب‌شده llama.cpp و مدل‌های اعلام‌شده در این محیط در دسترس نبودند؛ بنابراین آزمون دستگاه واقعی و latency مدل ادعا نمی‌شود. قبل از نمایشگاه حتماً نصب و آزمون روی لپ‌تاپ نهایی را انجام دهید.

## معماری

- `camera/capture.py`: خواندن دوربین در thread مستقل؛ فقط جدیدترین فریم در حافظه نگه داشته می‌شود و در قطع اتصال تلاش مجدد دارد.
- `perception/gesture_detector.py`: MediaPipe Tasks در حالت Video با tracking زمانی، confidence آستانه قابل تنظیم، استخراج نقاط دست و رسم اسکلت/کادر ژست روی نسخه نمایشی فریم. برچسب و درصد اطمینان نیز کنار تصویر نمایش داده می‌شود؛ نسخه خام بدون overlay برای VLM باقی می‌ماند.
- `perception/state_machine.py`: ماشین hold بر پایه monotonic time، grace period، trigger یکتا و نیاز به رهاکردن برای مسلح‌شدن دوباره.
- `perception/image_quality.py`: کنترل روشنایی، شارپنس و فریم خالی.
- `inference/llama_client.py`: کشف مدل از `/v1/models`، health check، ارسال JPEG data URL به OpenAI-compatible endpoint و اعتبارسنجی Pydantic؛ در خروجی خراب یک تلاش اصلاح.
- `core.py`: تنظیمات، قراردادهای Pydantic و نمره‌دهی قطعی (25/30/20/15/10 درصد).
- `main.py`: FastAPI، WebSocket، orchestration و پنجره زنده.
- `static/`: رابط RTL، تصویر زنده و صفحه نتیجه.

## نصب ویندوز

Python 3.12 و Astral `uv` لازم است. در PowerShell داخل مسیر پروژه:

```powershell
uv python pin 3.12
uv sync
Copy-Item .env.example .env
```

برای تشخیص ژست، فایل رسمی MediaPipe Gesture Recognizer را در PowerShell از داخل پوشه پروژه دریافت کنید:

```powershell
New-Item -ItemType Directory -Force assets | Out-Null
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task" -OutFile "assets\gesture_recognizer.task"
```

این فایل مدل زبانی نیست. بدون آن رابط و دوربین بالا می‌آیند اما تشخیص ژست فعال نخواهد بود. برای اجرای آفلاین فایل را پیش از نمایشگاه آماده کنید.

## سرور مدل

از ترمینال PowerShell جداگانه، مسیر و دستور واقعی اجرای سرور را مطابق تنظیمات موجود خودتان به کار ببرید:

```powershell
& "$HOME\.gemini\antigravity\scratch\uav-tools\start-vlm-server.ps1"
```

اگر اسکریپت جای دیگری است، همان مسیر واقعی را جایگزین کنید؛ برنامه فایل مدل یا مسیر وزن‌ها را حدس نمی‌زند. اطمینان از پاسخ:

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod http://127.0.0.1:8080/v1/models
```

در `GET /v1/models` باید مدل فعال برگردد. آزمون واقعی تصویر multimodal وابسته به راه‌اندازی سرور Qwen3-VL و projector همان نصب است؛ برنامه عکس را با `image_url` و data URL می‌فرستد. هیچ structured output اجباری ندارد و خروجی با Pydantic اعتبارسنجی می‌شود.

## اجرا و آزمون

```powershell
Copy-Item .env.example .env -ErrorAction SilentlyContinue
uv run uvicorn xerox_style_scan.main:app --app-dir src --host 0.0.0.0 --port 8000
```

سپس `http://127.0.0.1:8000` را باز کنید. در صورت آماده بودن دوربین، مدل و asset ژست، فریم زنده نمایش داده می‌شود. آدرس status: `/api/status`.

```powershell
uv run pytest -q
uv run ruff check .
uv run ty check src
```

تست اتصال واقعی مدل را فقط با سرور روشن انجام دهید؛ تست integration آفلاین عمداً باید خطای امن را بررسی کند. برای آزمون دستی واقعی تصویر، با وب‌کم متصل، ژست دست و API مدل، بررسی کنید که Open_Palm پس از سه ثانیه دقیقاً یک بار تحلیل را آغاز کند.

## تنظیمات

تنظیمات در `.env` هستند؛ `.env.example` الگو است. `CAMERA_INDEX`, ابعاد و FPS، `GESTURE_HOLD_SECONDS`, `OPEN_PALM_THRESHOLD`, grace period، آدرس health/API، timeout مدل و مدت نمایش نتیجه قابل تغییرند. `STORE_IMAGES=false` پیکربندی اجباری privacy است؛ برنامه هیچ مسیر ذخیره عکس ندارد. `MIRROR_PREVIEW` تصویر پیش‌نمایش را آینه می‌کند؛ ارسال مدل از تصویر اصلی و بدون overlay است.

## Fullscreen / Kiosk

`start-kiosk.ps1` برنامه را اجرا و مرورگر Edge را در حالت kiosk باز می‌کند. از `start-app.ps1` برای اجرای معمولی و `stop-app.ps1` برای توقف استفاده کنید. برای نصب نمایشگاهی، Edge را نصب داشته باشید.

## خطاهای رایج

- **دوربین نیست/اشغال است:** برنامه‌های دیگر دوربین را ببندید، `CAMERA_INDEX` را تغییر دهید و Windows Camera privacy permission را فعال کنید.
- **ژست آماده نیست:** `assets\gesture_recognizer.task` و نصب درست `mediapipe` را بررسی کنید.
- **سرور مدل خاموش است:** سرور بومی را جداگانه بالا بیاورید، سپس `/health` و `/v1/models` را بررسی کنید.
- **مدل تصویر نمی‌پذیرد:** مطمئن شوید همان سرور با multimodal projector بالا آمده و آزمون تصویری نسخه نصب‌شده را انجام دهید.
- **تصویر تار/تاریک است:** نور روبه‌رو و فاصله مناسب را تنظیم کنید.
- **صفحه بدون تصویر:** دسترسی دوربین مرورگر لازم نیست؛ برنامه سرور از OpenCV می‌خواند. وضعیت `/api/status` را ببینید.

## حریم خصوصی و محدودیت‌های عملی

فریم‌های زنده در حافظه نگه داشته می‌شوند، در logها چاپ نمی‌شوند و فایل دائمی ساخته نمی‌شود. با فعال‌شدن توصیف ظاهر قابل مشاهده، پیام رضایت در رابط نیز این مورد را صریحاً اعلام می‌کند. تحلیل فقط به `127.0.0.1` ارسال می‌شود. برای شخص بعدی، ژست باید رها شود تا ماشین دوباره مسلح گردد. تشخیص چند نفر با شمارش انسان/هویت انجام نمی‌شود؛ recognizer فقط اطمینان می‌دهد یک دسته gesture کاندیدا دیده شده است، بنابراین محدوده مرکزی بصری راهنمایی است نه تشخیص قطعی تعداد افراد.

این محیط عامل فاقد Windows، uv، دوربین، llama-server و وزن‌ها بود؛ آزمون ۳۰ دقیقه‌ای، CPU/GPU/RAM/VRAM و end-to-end latency روی دستگاه واقعی قابل گزارش نیست و باید روی دستگاه غرفه اندازه‌گیری شود.
