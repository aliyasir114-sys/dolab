# الفيديو الترويجي لدولاب / DOLAB promo video

فيديو 90 ثانية، عمودي 1080×1920، 30 إطاراً في الثانية، بتعليق صوتي بصوتين ونص مرافق وموسيقى، يُبنى بالكود من لقطات حقيقية للموقع ببيانات تجريبية. التصميم: [`docs/superpowers/specs/2026-12-07-promo-video-design.md`](../../docs/superpowers/specs/2026-12-07-promo-video-design.md)، والإخطار #118.
A 90-second vertical (1080×1920, 30 fps) promo with a two-voice narration, subtitles and music, built in code from real screens of the site with demo data.

الصوت: ElevenLabs للتعليق (يحتاج مفتاحاً في `ELEVENLABS_API_KEY` أو بروكسي يضيفه)، والموسيقى مؤلَّفة بالكود. انظر §11 في التصميم. / Voice: ElevenLabs; music: synthesised in code.

## المتطلبات / Requirements

Node 22، و ffmpeg و ffprobe، و Playwright مع Chromium: مرة واحدة داخل `promo/video` نفّذ `npm install && npx playwright install chromium` (إن لم يكن Playwright مثبّتاً على الجهاز). ونسخة العرض من الموقع والخادم على `localhost:3000` و`localhost:8000` (بيانات تجريبية فقط):
- **بـ Docker:** كما في [`docs/ops/demo.md`](../../docs/ops/demo.md).
- **بدون Docker** (هكذا بُني الإصدار الأول): الخادم من `services/api` بـ `uvicorn app.main:app --port 8000`، بإعدادات `development` و SQLite كما في `demo/docker-compose.yml`، و `DOLAB_CORS_ORIGINS=http://localhost:3000`. والموقع من `apps/web` بـ `NEXT_PUBLIC_API_URL=http://localhost:8000/v1 npm run build`، ثم `DOLAB_API_URL=http://localhost:8000/v1 DOLAB_WEB_ORIGIN=http://localhost:3000 npm start -- -p 3000`.

## الخطوات / Steps

من جذر المستودع / from the repository root (`ar`، أو `en`، أو `ar,en`):

```
node promo/video/scripts/make-photos.mjs        # اقتطاع صور القطع الـ 12 من assets/supplied/ إلى assets/photos/
node promo/video/scripts/seed.mjs ar             # تعبئة الحساب التجريبي عبر الـ API (يُعاد بأمان)
node promo/video/scripts/capture.mjs ar          # لقطات الموقع إلى shots/ar/ (يعيد التعبئة أولاً)
NODE_USE_ENV_PROXY=1 node promo/video/scripts/voice.mjs ar   # تسجيل التعليق إلى assets/voice/ar/ (يتخطى ما لم يتغيّر)
node promo/video/scripts/render.mjs ar           # out/dolab-promo-ar.silent.mp4 (نحو 3 دقائق)
node promo/video/scripts/mix.mjs ar              # الموسيقى + الصوت → out/dolab-promo-ar.mp4
node promo/video/scripts/check-video.mjs ar      # الفحص ولوحة out/contact-ar.png
PROMO_LANGS=ar node --test promo/video/test/*.test.mjs
```

**نسخة الصور / Photo cut** (من صور فيديو Gemini، §14 في التصميم). ضع فيديو Gemini في `assets/supplied/gemini/source.mp4`، ثم:

```bash
python3 -I promo/video/scripts/plates.py          # الصور، تحتاج numpy و opencv-python-headless
PROMO_CUT=photo node promo/video/scripts/render.mjs ar && PROMO_CUT=photo node promo/video/scripts/mix.mjs ar
PROMO_CUT=photo node promo/video/scripts/check-video.mjs ar   # out/dolab-promo-ar-photo.mp4
```

## التعديل / Changing it

- **التعليق الصوتي وتوقيته والنص المرافق:** [`composition/narration.js`](composition/narration.js) وحده، ثم `voice` و`render` و`mix`.
- **النصوص والرابط:** [`composition/copy.js`](composition/copy.js) وحده (`SITE_URL` الآن `dolab.app` مؤقتاً). ثم `render` من جديد.
- **التوقيت:** [`composition/timeline.js`](composition/timeline.js). **كل مشهد:** `composition/scenes/<id>.js`، دالة `render(root, p, ctx)` تعتمد على `p` وحدها.
- **المعاينة:** افتح `composition/index.html?lang=ar` عبر خادم من جذر المستودع، ثم `await seek(40)` في الكونسول.
- **القطع:** [`assets/photos.json`](assets/photos.json): لكل قطعة صورة مصدر في `assets/supplied/` (صور Ali، خارج git) ومستطيل اقتطاع 4:5. انظر [`assets/CREDITS.md`](assets/CREDITS.md).

لا تُحفظ في git: `assets/supplied/` و `assets/photos/` و `assets/voice/` و `shots/` و `out/`. / Not committed: generated images, screenshots, videos.
