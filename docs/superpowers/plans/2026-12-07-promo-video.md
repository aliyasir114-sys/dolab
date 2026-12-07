# DOLAB promo video Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two silent 90-second vertical MP4s (`dolab-promo-ar.mp4`, `dolab-promo-en.mp4`) built from code, showing the real DOLAB web app with demo data, then a "coming soon" glimpse.

**Architecture:** The demo stack (`demo/`, Docker) runs locally and a seed script fills two demo accounts (ar, en) through the API with free-licence clothing photos. Playwright takes still screenshots of the real screens. One HTML composition draws every frame as a pure function of time `t` (`window.seek(t)`); a render script screenshots each of the 2700 frames and pipes them into ffmpeg.

**Tech Stack:** Node 22 (ES modules, `node:test`), Playwright (preinstalled, `require('playwright')`, no npm install), ffmpeg/ffprobe, Docker Compose, plain HTML/CSS/JS. No new npm dependencies.

**Spec:** `docs/superpowers/specs/2026-12-07-promo-video-design.md`

## Global Constraints

- Output: 1080×1920, 30 fps, exactly 90 s (2700 frames), H.264, `yuv420p`, no audio track.
- Two versions from one source: `ar` (RTL) and `en` (LTR).
- Colours in the video's own elements: `#080808`, `#F5F5F5` and greys only. Clothing photos inside screenshots are exempt.
- Fonts: IBM Plex Sans Arabic (ar) and Space Grotesk (en), from `apps/web/public/fonts`.
- Name: «دولاب» / «DOLAB» only. Never «دولاب زول», «Dolab Zol», «Zol».
- Deferred features (stylist, try-on, heritage, donation, market) appear only in scene 8, under «قريباً» / «Coming soon».
- No real people (faces or personal data) in any frame. No statistics without a source.
- Site URL is the single config value `SITE_URL = "dolab.app"` (placeholder decided by Ali).
- Text safe zone: nothing written within 220 px of the top or 420 px of the bottom.
- Photos: licence in {`CC0`, `Unsplash`, `Pexels`} only, recorded in `promo/video/assets/CREDITS.md`.
- Committed: sources and scripts. Not committed (`promo/video/.gitignore`): `assets/photos/`, `shots/`, `out/`.
- Scene boundaries (seconds): 1 `hook` 0–4, 2 `problem` 4–12, 3 `logo` 12–18, 4 `snap` 18–35, 5 `sorted` 35–50, 6 `story` 50–62, 7 `insight` 62–75, 8 `soon` 75–83, 9 `cta` 83–90.
- Copy is fixed verbatim by the spec's storyboard table (§5); `copy.js` carries it exactly.
- Repo rules (AGENTS.md): work on `ccr-a1c6d758-xs33qi`, notice #118, no writes to `apps/`, `services/`, `design/`; WORKLOG line at the end.

## Review Focus

1. **Arabic lines containing Latin** («ابدأ الآن: dolab.app», «قريباً على Android»): bidi must keep the URL and word intact and on the reading side; owned by Task 5 (test `bidi_isolated`).
2. **Fonts not yet loaded when a frame is captured** gives fallback-font frames: Task 4 (`seek` resolves only after `document.fonts.ready`; test `fonts_loaded`).
3. **Text inside the platform UI zones** (top 220, bottom 420): Task 5 and 6 (test `safe_zone` at each scene's midpoint).
4. **Running the seed twice** must not double the wardrobe: Task 2 (test: two runs → 12 items).
5. **Seeking out of order** (render retries, contact sheet) must give the same frame as seeking fresh: Task 4 (test `seek_deterministic`).

---

## File structure

```
promo/video/
  README.md                 how to run everything, one command per step
  .gitignore                assets/photos/ shots/ out/
  assets/photos.json        12 photo entries (manifest, source of truth)
  assets/CREDITS.md         generated from photos.json
  assets/icon.svg           copied from branch claude/app-icon (apps/web/app/icon.svg)
  scripts/lib.mjs           shared: paths, API base, demo accounts, ffprobe wrapper
  scripts/fetch-photos.mjs  download manifest photos, write CREDITS.md
  scripts/seed.mjs          fill demo accounts through the API
  scripts/capture.mjs       screenshots of the live site per locale
  scripts/render.mjs        frames → ffmpeg → out/dolab-promo-<lang>.mp4
  scripts/check-video.mjs   ffprobe + colour + contact sheet
  composition/index.html    1080×1920 stage, loads fonts and modules
  composition/copy.js       all on-screen text, ar + en, and SITE_URL
  composition/timeline.js   SCENES table, sceneAt(t), ease helpers
  composition/stage.js      window.seek(t), DOM per scene
  composition/scenes/*.js   one module per scene: render(el, p, ctx)
  composition/style.css     tokens copied from theme.css, phone frame, type
  test/*.test.mjs           node:test suites
```

---

### Task 1: Photo manifest and credits

**Files:**
- Create: `promo/video/assets/photos.json`, `promo/video/scripts/lib.mjs`, `promo/video/scripts/fetch-photos.mjs`, `promo/video/.gitignore`
- Test: `promo/video/test/manifest.test.mjs`

**Interfaces:**
- Produces: `photos.json` is an array of `{file, name_ar, name_en, category_ar, category_en, color_ar, color_en, status, wears, source_url, download_url, author, license}`; `status` ∈ API enum (`available`, `laundry`, `for_sale`, `stored`). `lib.mjs` exports `ROOT`, `PHOTOS_DIR`, `SHOTS_DIR`, `OUT_DIR`, `readManifest(): Promise<Photo[]>`.

- [ ] **Step 1: Write the failing test** `manifest.test.mjs`: `readManifest()` has exactly 12 entries; every field above non-empty; `license` ∈ `["CC0","Unsplash","Pexels"]`; `file` names unique and end in `.jpg`; statuses include `available` (≥6), `laundry` (≥2), `for_sale` (≥2); `wears` integers 0–30, at least two entries with `wears === 0` (so the dashboard shows forgotten pieces); no `name_*` contains `Zol` or `زول`.
- [ ] **Step 2: Run** `node --test promo/video/test/` → FAIL (no manifest).
- [ ] **Step 3: Find 12 photos** of single garments on a plain background, no person, mixed men's and women's items and colours. Check the network first: `curl -sI https://images.unsplash.com/` and `https://images.pexels.com/` and `https://upload.wikimedia.org/`; use the first reachable source. Open each photo's page and confirm its licence before adding it. Fill `photos.json`.
- [ ] **Step 4: Implement** `fetch-photos.mjs`: downloads each `download_url` to `assets/photos/<file>` (skip if present), resizes nothing, then writes `CREDITS.md` (table: file, author, source link, licence). Run it; expected: 12 files, each > 20 KB.
- [ ] **Step 5: Run tests** → PASS. Look at all 12 photos (Read tool) and replace any that shows a person.
- [ ] **Step 6: Commit** `photos.json`, `CREDITS.md`, scripts, test, `.gitignore`: "Promo video: free-licence photo manifest and credits (notice #118)".

### Task 2: Demo stack and seed

**Files:**
- Create: `promo/video/scripts/seed.mjs`
- Modify: `promo/video/scripts/lib.mjs` (add `API = "http://localhost:8000/v1"`, `WEB = "http://localhost:3000"`, `ACCOUNTS = {ar: {email: "demo-ar@dolab.test", password: ...}, en: {...}}`, `api(path, {token, method, json, form})`)
- Test: `promo/video/test/seed.test.mjs` (skips with a message when `GET /health` fails)

**Interfaces:**
- Consumes: `readManifest()`, `PHOTOS_DIR`.
- Produces: `seed(locale: "ar"|"en"): Promise<{token, items: {id, file}[]}>`; CLI `node scripts/seed.mjs` seeds both.

- [ ] **Step 1: Start the demo stack** as in `docs/ops/demo.md` (`demo/.env` with a random `DEMO_JWT_SECRET`, `docker compose -f docker-compose.yml -f docker-compose.local.yml up -d --build`). Expected: `curl -s localhost:8000/health` returns OK and `localhost:3000` answers. `demo/.env` stays uncommitted.
- [ ] **Step 2: Write the failing test**: after `seed("ar")` twice in a row, `GET /v1/items` has 12 items; names match `name_ar`; each item has 1 photo; statuses match the manifest; `GET /v1/me/dashboard` reports a non-zero utilisation value. Same for `en`.
- [ ] **Step 3: Run** → FAIL.
- [ ] **Step 4: Implement** `seed(locale)`: register (`RegisterIn`, `locale`, `timezone: "Africa/Khartoum"`), or log in if the account exists; delete every existing item (idempotence); for each manifest entry `POST /v1/items` (name, category, primary_color, `color_confirmed: true`), `POST /photos` (multipart, field per the OpenAPI schema), `PATCH` status when not `available`, then `wears` × `POST /wear` with `worn_on` spread over the last 60 days (distinct dates, newest first).
- [ ] **Step 5: Run tests** → PASS. Open `localhost:3000/ar/wardrobe` once to eyeball it.
- [ ] **Step 6: Commit** "Promo video: seed demo accounts through the API (notice #118)".

### Task 3: Screenshots of the live site

**Files:**
- Create: `promo/video/scripts/capture.mjs`
- Test: `promo/video/test/capture.test.mjs`

**Interfaces:**
- Consumes: `ACCOUNTS`, `WEB`, `SHOTS_DIR`, seeded data.
- Produces: `SHOTS_DIR/<locale>/<name>.png` for `SHOT_NAMES = ["wardrobe-all","wardrobe-laundry","wardrobe-for_sale","new-empty","new-filled","new-photo","item","item-worn","dashboard"]` (exported from `lib.mjs`). Phone viewport 390×844, `deviceScaleFactor: 3`; `dashboard` is `fullPage`.

- [ ] **Step 1: Write the failing test**: for both locales every `SHOT_NAMES` file exists, is 1170 px wide, and (except `dashboard`) 2532 px tall; `item-worn` differs from `item` (bytes).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `capture(locale)`: sign in through the UI (`#email`, `#password`, as in `apps/web/e2e/smoke.test.ts`), visit each screen, wait for network idle and images, screenshot. Filters by clicking the status filter controls. `new-filled` fills `#name`, `#category`, `#primaryColor` with the first manifest entry; `new-photo` sets the file input; do not submit. `item` / `item-worn`: the first `available` item before and after pressing the wear-today button, then delete that one wear (`GET /history`, or re-run the seed) so captures stay repeatable.
- [ ] **Step 4: Run tests** → PASS. Look at every screenshot; none may show a person or an error state.
- [ ] **Step 5: Commit** "Promo video: capture real screens per locale (notice #118)".

### Task 4: Composition core (stage, timeline, copy)

**Files:**
- Create: `composition/index.html`, `composition/style.css`, `composition/copy.js`, `composition/timeline.js`, `composition/stage.js`, `promo/video/assets/icon.svg`
- Test: `promo/video/test/timeline.test.mjs`, `promo/video/test/stage.test.mjs`

**Interfaces:**
- Produces:
  - `timeline.js`: `DURATION = 90`, `FPS = 30`, `SCENES: {id, start, end}[]` (Global Constraints values), `sceneAt(t): {scene, p}` with `p ∈ [0,1)` progress inside the scene, `ease.out(x)`, `ease.inOut(x)`, `step(p, a, b)` (0→1 between a and b, clamped).
  - `copy.js`: `SITE_URL`, `COPY = {ar: {...}, en: {...}}`, keys `hook, problem, snap, sorted, story, insight, soon, cta, android, soonBadge` with the spec's exact strings; `dir(lang)`.
  - `stage.js`: `window.seek(t): Promise<void>` (renders frame `t`, resolves after fonts and images are ready), `window.ready: Promise<void>`. Page URL `index.html?lang=ar|en`.
  - Scene module contract: `export function render(root: HTMLElement, p: number, ctx: {lang, dir, copy, shots: (name)=>url, t})`.
  - Served over `http://localhost:4173` by `lib.mjs` `serveStatic(): Promise<{url, close}>` (Node `http`, root `promo/video/`, so `../shots/` and `../assets/` resolve).

- [ ] **Step 1: Write failing tests**: `timeline.test.mjs` — scenes contiguous from 0 to 90 with the nine ids in order; `sceneAt(0).scene.id === "hook"`, `sceneAt(89.999).scene.id === "cta"`, `sceneAt(83).scene.id === "cta"`; `COPY.ar` and `COPY.en` have identical key sets, `COPY.ar.hook === "دولابك مليان… وما عندك شي تلبسه؟"`, `COPY.en.cta` contains `SITE_URL`; no string contains `Zol`/`زول`. `stage.test.mjs` (Playwright): `fonts_loaded` — after `ready`, `document.fonts.check('700 64px "IBM Plex Sans Arabic"')` and `Space Grotesk` both true; `seek_deterministic` — screenshot after `seek(10)` equals screenshot after `seek(40)` then `seek(10)`; `<html dir>` is `rtl` for ar, `ltr` for en.
- [ ] **Step 2: Run** `node --test promo/video/test/` → FAIL.
- [ ] **Step 3: Implement** the five files; scenes not yet written render an empty stage with the scene id in grey (placeholder kept until Tasks 5–6). Copy the colour and font tokens from `apps/web/app/theme.css` into `style.css`; `@font-face` points at `../../../apps/web/public/fonts/` — or copy the five woff2 files plus `licenses/` into `promo/video/assets/fonts/` if the static server root forbids `..` (pick one, say which in README). Get `icon.svg` with `git show origin/claude/app-icon:apps/web/app/icon.svg` (or from `main` if #117 merged).
- [ ] **Step 4: Run tests** → PASS.
- [ ] **Step 5: Commit** "Promo video: composition stage, timeline and copy (notice #118)".

### Task 5: Type and brand scenes (1 hook, 2 problem, 3 logo, 9 cta)

**Files:**
- Create: `composition/scenes/hook.js`, `problem.js`, `logo.js`, `cta.js`
- Test: `promo/video/test/scenes-type.test.mjs`

**Interfaces:**
- Consumes: scene module contract, `COPY`, `ease`, `step`, `icon.svg`, photos via `ctx.shots` is not used here; `problem` uses greyscale thumbnails of `assets/photos/*` (CSS `filter: grayscale(1)`) or simple grey garment shapes — builder's choice (spec §7).

- [ ] **Step 1: Write failing tests**, both languages, at each scene's midpoint: `safe_zone` — every element with text has a bounding box with `top ≥ 220` and `bottom ≤ 1500`; `bidi_isolated` — in `cta` the URL is inside a `<bdi>` or `dir="ltr"` element whose `textContent === SITE_URL`, and the Android line likewise wraps `Android`; `grey_only` — screenshot of `hook`, `logo`, `cta` midpoints has every pixel with `max(|r−g|,|g−b|,|r−b|) ≤ 6`; `hook` at `t=0.2` shows fewer words than at `t=3.5` (word-by-word reveal).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** the four scenes per spec §5: hook black text on `#F5F5F5`, word by word on half-second beats; problem pieces pile and overlap, then its line; logo cuts to `#080808`, icon then name; cta icon, `SITE_URL` large, Android line smaller. Horizontal motion follows `ctx.dir` (enters from the right in ar).
- [ ] **Step 4: Run tests** → PASS. Write a quick contact sheet (`check-video.mjs --frames-only`, Task 7, or a temporary screenshot loop) and look at all four scenes in both languages.
- [ ] **Step 5: Commit** "Promo video: hook, problem, logo and call-to-action scenes (notice #118)".

### Task 6: App scenes (4 snap, 5 sorted, 6 story, 7 insight) and 8 soon

**Files:**
- Create: `composition/scenes/snap.js`, `sorted.js`, `story.js`, `insight.js`, `soon.js`, `composition/phone.js` (`phoneFrame(root, src, {scrollY, tap: {x, y, p} | null})`)
- Test: `promo/video/test/scenes-app.test.mjs`

**Interfaces:**
- Consumes: `ctx.shots(name)` → `../shots/<lang>/<name>.png` (Task 3 `SHOT_NAMES`), scene contract.
- Produces: `phoneFrame` used by all five scenes.

- [ ] **Step 1: Write failing tests**, both languages: `safe_zone` for caption text at each midpoint; each app scene's phone shows the screenshots in this order — snap: `new-empty`→`new-filled`→`new-photo`; sorted: `wardrobe-all`→`wardrobe-laundry`→`wardrobe-for_sale`; story: `item`→`item-worn`; insight: `dashboard` scrolled from top toward bottom (assert `img.src` at p=0.1 and p=0.9; for insight assert scrollY grows); `soon` contains the `soonBadge` text and no `<img>` from `shots/` (deferred screens are redrawn, never captured); `grey_only` on `soon` midpoint.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `phoneFrame` (dark grey rounded frame, screenshot scaled to fit ~760 px wide, tap ring that grows and fades) and the five scenes with their captions from `COPY`. `soon`: two simplified phone screens redrawn in HTML from the structure of `design/Stylist.dc.html` (occasion chips, an outfit of 3 slots, "complete from your wardrobe" vs "missing a piece") and `design/TryOn.dc.html` (silhouette, garment strip), all greys, with a large «قريباً» / «Coming soon» badge across them.
- [ ] **Step 4: Run tests** → PASS. Look at a contact sheet of all nine scenes in both languages.
- [ ] **Step 5: Commit** "Promo video: app scenes from real screens and the coming-soon scene (notice #118)".

### Task 7: Render and verify the MP4s

**Files:**
- Create: `promo/video/scripts/render.mjs`, `promo/video/scripts/check-video.mjs`
- Test: `promo/video/test/video.test.mjs` (skips when `out/` files are missing)

**Interfaces:**
- Consumes: `serveStatic()`, `window.seek`, `FPS`, `DURATION`.
- Produces: `out/dolab-promo-<lang>.mp4`, `out/contact-<lang>.png` (one frame from each scene's midpoint, 3×3 grid). CLI: `node scripts/render.mjs ar|en|all`, `node scripts/check-video.mjs ar|en|all`.

- [ ] **Step 1: Write the failing test**: per language, ffprobe reports width 1080, height 1920, `r_frame_rate` `30/1`, codec `h264`, `pix_fmt` `yuv420p`, `nb_frames` 2700, duration 90.0 ± 0.04, and no audio stream; frames extracted at 2 s, 15 s and 86 s pass `grey_only`.
- [ ] **Step 2: Run** → FAIL (no output).
- [ ] **Step 3: Implement** `render.mjs`: one page at viewport 1080×1920, `deviceScaleFactor: 1`; for frame `i` in 0..2699 `await seek(i / 30)`, `page.screenshot({type: "png"})`, write into ffmpeg stdin (`-f image2pipe -framerate 30 -i - -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -movflags +faststart -an`). Respect stdin backpressure (`drain`). Print progress every 300 frames. `check-video.mjs` runs the ffprobe checks and builds the contact sheet (ffmpeg `select` + `tile=3x3`).
- [ ] **Step 4: Render both** and run tests → PASS. Watch the contact sheets; spot-check a few seconds around each scene cut.
- [ ] **Step 5: Commit** scripts and test "Promo video: render to MP4 and verify (notice #118)".

### Task 8: Docs, hand-over, close out

**Files:**
- Create: `promo/video/README.md`
- Modify: `docs/WORKLOG.md` (one line, format of the existing entries)

- [ ] **Step 1: Write** `README.md` (Arabic first, then English, like the repo): what it is, prerequisites (Docker, Node 22, ffmpeg, Playwright), the commands in order (`demo up` → `fetch-photos` → `seed` → `capture` → `render all` → `check-video all` → `node --test`), how to change copy or `SITE_URL`, where outputs land, the licence note pointing at `CREDITS.md`.
- [ ] **Step 2: Run the full pipeline from a clean `shots/` and `out/`** following README word for word; expected: both MP4s pass `check-video`, `node --test promo/video/test/` all pass.
- [ ] **Step 3: Add the WORKLOG line**, commit "Promo video: README and WORKLOG (notice #118)", push the branch.
- [ ] **Step 4: Send Ali** both MP4s and contact sheets (SendUserFile). Ask before opening the pull request that links notice #118 (AGENTS.md §3.5–3.7: the author merges once checks pass, then closes the notice).
