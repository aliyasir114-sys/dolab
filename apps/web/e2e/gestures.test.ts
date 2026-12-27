// Gestures on a phone (notice #204): swipe between an item's photos, pull down to refresh, a long
// press on a card for its quick actions, the outfit dots, and the page rising into place. Real
// touch events through the browser's DevTools protocol. Runs against the real API.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type CDPSession, type Page } from "playwright";
import { ar } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-gestures-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAIAAABvFaqvAAAAPUlEQVR4XmP8+vUrAzUAEzUMAYHBZxALpteEhYUJ+vft27doagaf10ZdRBiMhhFhMBpGhAHVwohxtMwmCAAUwAjvo9jZ5AAAAABJRU5ErkJggg==",
  "base64",
);

let browser: Browser;
let page: Page;
let cdp: CDPSession;
const problems: string[] = [];

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  page = await context.newPage();
  cdp = await context.newCDPSession(page);
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
});

after(async () => {
  await browser?.close();
});

type Point = { x: number; y: number };
const touch = (type: "touchStart" | "touchMove" | "touchEnd", at?: Point) =>
  cdp.send("Input.dispatchTouchEvent", { type, touchPoints: at ? [{ x: at.x, y: at.y }] : [] });

/** A finger from one point to another, in small steps. */
async function drag(from: Point, to: Point, steps = 8) {
  await touch("touchStart", from);
  for (let i = 1; i <= steps; i++) {
    await touch("touchMove", { x: from.x + ((to.x - from.x) * i) / steps, y: from.y + ((to.y - from.y) * i) / steps });
  }
  await touch("touchEnd");
}

async function centre(selector: string): Promise<Point> {
  const box = await page.locator(selector).first().boundingBox();
  assert.ok(box, selector);
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

async function addItem(name: string, category: string, photos = 0) {
  await page.goto(`${WEB}/ar/wardrobe/new`);
  await page.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await page.fill("#name", name);
  await page.fill("#category", category);
  if (photos) {
    await page.setInputFiles("#photos", Array.from({ length: photos }, (_, n) => ({ name: `p${n}.png`, mimeType: "image/png", buffer: PNG })));
  }
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);
}

test("swipe, pull to refresh, long press and outfit dots on a phone (Arabic)", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();

  await addItem("قميص أبيض", "قميص", 2);
  await addItem("بنطلون أسود", "بنطلون");
  await addItem("جلابية بيضاء", "جلابية");
  await addItem("حذاء أسود", "حذاء");

  // A page reached from another rises into place, and only moves: its text is never hidden. The
  // first page of a visit stays still.
  await page.goto(`${WEB}/ar/wardrobe`);
  await page.locator(".item-card").first().waitFor();
  assert.equal(await page.locator(".page-inner").getAttribute("data-enter"), null);
  await page.getByRole("navigation", { name: ar.nav.main }).getByRole("link", { name: ar.nav.stylist }).click();
  await page.getByRole("heading", { level: 1, name: ar.stylist.title }).waitFor();
  assert.equal(await page.locator(".page-inner").evaluate((el) => getComputedStyle(el).animationName), "rise");
  await page.getByRole("navigation", { name: ar.nav.main }).getByRole("link", { name: ar.nav.wardrobe }).click();
  await page.locator(".item-card").first().waitFor();

  // Long press on a card: its quick actions, not the item page.
  const card = page.locator(".item-card", { hasText: "بنطلون أسود" });
  const at = await (async () => { const b = (await card.boundingBox())!; return { x: b.x + b.width / 2, y: b.y + 60 }; })();
  await touch("touchStart", at);
  await page.waitForTimeout(700);
  await touch("touchEnd");
  const sheet = page.getByRole("dialog", { name: "بنطلون أسود" });
  await sheet.waitFor();
  assert.match(page.url(), /\/ar\/wardrobe$/);
  await page.screenshot({ path: `${SHOTS}/gestures-quick-ar.png` });
  await sheet.getByRole("button", { name: `انقلها إلى: ${ar.status.laundry}` }).click();
  await sheet.waitFor({ state: "detached" });
  await page.locator(".toast").getByText(`بنطلون أسود: ${ar.status.laundry}`).waitFor();
  await card.locator(".status-pill").getByText(ar.status.laundry).waitFor();

  // A short tap still opens the item.
  await page.locator(".item-card", { hasText: "قميص أبيض" }).locator(".item-link").tap();
  await page.getByRole("heading", { level: 1, name: "قميص أبيض" }).waitFor();

  // Swipe between the photos. In Arabic the next one is brought in with a swipe to the right.
  const count = page.locator(".photo-count");
  await count.getByText("1 / 2").waitFor();
  const photo = await centre(".gallery-main");
  await drag({ x: photo.x - 100, y: photo.y }, { x: photo.x + 100, y: photo.y });
  await count.getByText("2 / 2").waitFor();
  await drag({ x: photo.x + 100, y: photo.y }, { x: photo.x - 100, y: photo.y });
  await count.getByText("1 / 2").waitFor();

  // Pull down at the top of the wardrobe to load it again.
  await page.goto(`${WEB}/ar/wardrobe`);
  await page.locator(".item-card").first().waitFor();
  const asked = page.waitForRequest((r) => r.method() === "GET" && /\/v1\/items\?/.test(r.url()));
  await drag({ x: 200, y: 200 }, { x: 200, y: 400 }, 12);
  await asked;
  await page.locator(".pull-refresh:not([data-active])").waitFor({ state: "attached" });

  // The outfits: a dot for each, and a tap on a dot brings that outfit in.
  await page.goto(`${WEB}/ar/stylist`);
  await page.locator(".outfit-card").first().waitFor();
  const dots = page.locator(".swipe-dot");
  assert.ok((await dots.count()) >= 2, "two outfits or more");
  assert.equal(await dots.first().getAttribute("aria-current"), "true");
  await dots.nth(1).click();
  await page.waitForFunction(() => document.querySelectorAll(".swipe-dot")[1]?.getAttribute("aria-current") === "true");
  await page.screenshot({ path: `${SHOTS}/gestures-stylist-ar.png` });

  assert.deepEqual(problems, []);
});
