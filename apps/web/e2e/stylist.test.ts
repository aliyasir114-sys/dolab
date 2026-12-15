// Phase 3, part 3b: the stylist page suggests outfits from the wardrobe, says why, records a wear
// and turns an outfit down (docs/proposals/phase-3-stylist.md). Runs against the real API, with
// its own account.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-stylist-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";

let browser: Browser;
let page: Page;
const problems: string[] = [];

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
  page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
});

after(async () => {
  await browser?.close();
});

async function addItem(name: string, category: string, colour: string) {
  await page.goto(`${WEB}/ar/wardrobe/new`);
  await page.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await page.fill("#name", name);
  await page.fill("#category", category);
  await page.fill("#primaryColor", colour);
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);
}

test("outfits from the wardrobe, why, wear and not for me (Arabic, then English)", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();

  await addItem("جلابية بيضاء", "جلابية", "أبيض");
  await addItem("قميص كحلي", "قميص", "كحلي");
  await addItem("بنطلون رمادي", "بنطلون", "رمادي");
  await addItem("حذاء أسود", "حذاء", "أسود");
  await addItem("كيلت", "كيلت", "أخضر");

  await page.getByRole("navigation", { name: ar.nav.main }).getByRole("link", { name: ar.nav.stylist }).click();
  await page.getByRole("heading", { level: 1, name: ar.stylist.title }).waitFor();
  const cards = page.locator(".outfit-card");
  await cards.first().waitFor();
  // The jalabiya alone, and the shirt with the trousers: both with the shoes, so both complete.
  assert.equal(await cards.count(), 2);
  for (const card of await cards.all()) {
    assert.equal(await card.locator(".outfit-badge").textContent(), ar.stylist.complete);
    await card.getByText("حذاء أسود").waitFor();
    await card.getByText("تناسب اليوم العادي.").waitFor();
  }
  // The kilt is not on the quick list, so the page says one item was left out.
  await page.getByText("قطع بلا نوع من القائمة السريعة: 1.", { exact: false }).waitFor();
  await page.screenshot({ path: `${SHOTS}/stylist-ar.png`, fullPage: true });

  // Wearing the first outfit records it, and it is not suggested again today.
  const first = await cards.first().locator("h2").getAttribute("id");
  await cards.first().getByRole("button", { name: ar.stylist.wear }).click();
  await page.getByRole("status").getByText(ar.stylist.worn).waitFor();
  await page.waitForFunction((id) => !document.getElementById(id!), first);
  assert.equal(await cards.count(), 1);

  // "Not for me" hides the other one.
  await cards.first().getByRole("button", { name: ar.stylist.dismiss }).click();
  await page.getByRole("status").getByText(ar.stylist.dismissed).waitFor();
  await page.getByText(ar.stylist.none).waitFor();
  assert.equal(await cards.count(), 0);

  // The occasion chips, in English: the same day, so nothing for travel either.
  await page.goto(`${WEB}/en/stylist`);
  await page.getByRole("heading", { level: 1, name: en.stylist.title }).waitFor();
  await page.getByText(en.stylist.none).waitFor();
  await page.getByLabel(en.stylist.occasions.travel).check();
  assert.ok(await page.getByLabel(en.stylist.occasions.travel).isChecked());
  await page.getByText(en.stylist.none).waitFor();
  await page.screenshot({ path: `${SHOTS}/stylist-en.png`, fullPage: true });

  assert.deepEqual(problems, []);
});
