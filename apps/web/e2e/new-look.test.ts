// The new look (notice #187): drawings where an item has no photo, wearing from the card, and the
// phone's bottom bar. Runs against the real API, with its own account.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const ITEMS = [["جلابية الجمعة", "جلابية", "أبيض"], ["بنطلون العمل", "بنطلون", "أسود"], ["عِمّة", "عِمّة", "أبيض"], ["كيلت", "كيلت", "أخضر"]];

let browser: Browser;
let context: BrowserContext;
let page: Page;
const problems: string[] = [];

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
  context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  page = await context.newPage();
  page.on("console", (m) => { if (m.type() === "error") problems.push(`console: ${m.text()}`); });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
});

after(async () => {
  await browser?.close();
});

test("drawings, wearing from the card and the bottom bar on a phone", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.screenshot({ path: `${SHOTS}/look-sign-up-ar.png`, fullPage: true });
  await page.fill("#email", `e2e-look-${Date.now()}@example.com`);
  await page.fill("#password", "a-long-test-password");
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();
  assert.equal(await page.locator(".rail .garment").count(), 0, "an empty wardrobe shows empty hangers");
  await page.screenshot({ path: `${SHOTS}/look-empty-ar.png` });
  for (const [name, category, colour] of ITEMS) {
    await page.goto(`${WEB}/ar/wardrobe/new`);
    await page.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
    await page.fill("#name", name);
    await page.fill("#category", category);
    await page.fill("#primaryColor", colour);
    await page.click("button[type=submit]");
    await page.waitForURL(/\/ar\/wardrobe$/);
  }

  const card = page.locator(".item-card").filter({ hasText: "بنطلون العمل" });
  await card.waitFor();
  assert.equal(await card.locator(".item-photo .garment").getAttribute("data-tone"), "dark");
  assert.equal(await page.locator(".item-photo .garment").count(), ITEMS.length);
  assert.equal(await page.locator(".rail .garment").count(), 2, "the imma and the unknown type do not hang");

  // A failure is said on the screen, beside the thumb, and the card stays as it was.
  await page.route("**/wear", (route) => route.abort());
  await card.getByRole("button", { name: ar.stylist.wear }).click();
  await page.locator(".toast").getByText(ar.common.network).waitFor();
  assert.ok(await page.locator(".toast").evaluate((el) => {
    const r = el.getBoundingClientRect();
    return r.top >= 0 && r.bottom <= innerHeight;
  }), "the failure is inside the screen");
  await card.getByRole("button", { name: ar.stylist.wear }).waitFor();
  await page.unroute("**/wear");
  assert.ok(problems.every((p) => p.includes("ERR_FAILED")), problems.join("; "));
  problems.length = 0;

  // Wearing from the card: once, said aloud, kept after a reload, and not sent again.
  let sent = 0;
  page.on("request", (r) => { if (r.method() === "POST" && r.url().endsWith("/wear")) sent += 1; });
  await card.getByRole("button", { name: ar.stylist.wear }).click();
  await page.locator(".toast").getByText(ar.itemPage.wornToday).waitFor();
  const worn = card.getByRole("button", { name: ar.itemPage.wearToday });
  assert.equal(await worn.getAttribute("aria-disabled"), "true");
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${SHOTS}/look-wardrobe-ar.png` });
  await worn.click({ force: true });
  assert.equal(sent, 1);

  // Taken back from the message, then recorded again: the server has it after a reload.
  await page.getByRole("button", { name: `${ar.itemPage.undoWear}: ${await card.locator(".item-name").textContent()}` }).click();
  await page.locator(".toast").getByText(ar.itemPage.wearUndone).waitFor();
  const again = card.getByRole("button", { name: ar.stylist.wear });
  assert.ok(await again.evaluate((el) => el === document.activeElement), "the focus goes back to the card");
  await again.click();
  await page.locator(".toast").getByText(ar.itemPage.wornToday).waitFor();
  await page.reload();
  await worn.waitFor();
  assert.equal(sent, 2);

  // The bar stays at the bottom of the screen and covers nothing at the end of the page.
  const nav = page.getByRole("navigation", { name: ar.nav.main });
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  const bar = (await page.locator(".app-sections").boundingBox())!;
  assert.equal(Math.round(bar.y + bar.height), 844);
  const last = (await page.locator(".item-card").last().boundingBox())!;
  assert.ok(last.y + last.height <= bar.y, `last card ends at ${last.y + last.height}, the bar starts at ${bar.y}`);
  await nav.getByRole("link", { name: ar.nav.dashboard }).click();
  await page.locator(".usage-ring").getByText("25%").waitFor();
  await page.waitForTimeout(1100);
  await page.screenshot({ path: `${SHOTS}/look-dashboard-ar.png`, fullPage: true });
  await nav.getByRole("link", { name: ar.nav.stylist }).click();
  await page.locator(".outfit-card").first().waitFor();
  await page.screenshot({ path: `${SHOTS}/look-stylist-ar.png` });

  await page.goto(`${WEB}/en/wardrobe`);
  await page.locator(".item-card").first().waitFor();
  await page.locator(".item-card").getByRole("button", { name: en.itemPage.wearToday }).waitFor();
  await page.screenshot({ path: `${SHOTS}/look-wardrobe-en.png`, fullPage: true });
  await page.setViewportSize({ width: 1280, height: 860 });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${SHOTS}/look-wardrobe-en-desktop.png` });
  await page.locator("a.item-link").first().click();
  await page.locator(".gallery-main .garment").waitFor();
  await page.screenshot({ path: `${SHOTS}/look-item-en-desktop.png` });
  // On the item's page: nothing to undo where the day was recorded before; undone after a new one.
  await page.goto(`${WEB}/en/wardrobe`);
  await page.locator(".item-card", { has: page.getByRole("button", { name: en.stylist.wear }) }).first().locator("a").click();
  const count = page.locator("dt", { hasText: en.itemPage.wearCount }).locator("xpath=following-sibling::dd");
  assert.equal(await count.textContent(), "0");
  await page.getByRole("button", { name: en.itemPage.wearToday }).click();
  await page.getByRole("button", { name: en.itemPage.undoWear }).click();
  await page.getByText(en.itemPage.wearUndone).waitFor();
  assert.equal(await count.textContent(), "0");
  assert.deepEqual(problems, []);
});

test("someone who turned motion off sees none", async () => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`${WEB}/ar/wardrobe`);
  await page.locator(".item-card").first().waitFor();
  assert.equal(await page.evaluate(() => document.getAnimations().length), 0);
});
