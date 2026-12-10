# الفيديو الترويجي لدولاب / DOLAB promo video

فيديو 90 ثانية، عمودي 1080×1920، 30 إطاراً في الثانية، بلا صوت، يُبنى بالكود من لقطات حقيقية للموقع ببيانات تجريبية. التصميم: [`docs/superpowers/specs/2026-12-07-promo-video-design.md`](../../docs/superpowers/specs/2026-12-07-promo-video-design.md)، والإخطار #118.
A 90-second vertical (1080×1920, 30 fps, silent) promo built in code from real screens of the site with demo data.

الصوت يُضاف عند النشر من مكتبة المنصة (Reels / TikTok / Shorts). / Add the sound on the platform when posting.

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
node promo/video/scripts/render.mjs ar           # out/dolab-promo-ar.mp4 (نحو 3 دقائق)
node promo/video/scripts/check-video.mjs ar      # الفحص ولوحة out/contact-ar.png
PROMO_LANGS=ar node --test promo/video/test/*.test.mjs
```

## التعديل / Changing it

- **النصوص والرابط:** [`composition/copy.js`](composition/copy.js) وحده (`SITE_URL` الآن `dolab.app` مؤقتاً). ثم `render` من جديد.
- **التوقيت:** [`composition/timeline.js`](composition/timeline.js). **كل مشهد:** `composition/scenes/<id>.js`، دالة `render(root, p, ctx)` تعتمد على `p` وحدها.
- **المعاينة:** افتح `composition/index.html?lang=ar` عبر خادم من جذر المستودع، ثم `await seek(40)` في الكونسول.
- **القطع:** [`assets/photos.json`](assets/photos.json): لكل قطعة صورة مصدر في `assets/supplied/` (صور Ali، خارج git) ومستطيل اقتطاع 4:5. انظر [`assets/CREDITS.md`](assets/CREDITS.md).

لا تُحفظ في git: `assets/supplied/` و `assets/photos/` و `shots/` و `out/`. / Not committed: generated images, screenshots, videos.
