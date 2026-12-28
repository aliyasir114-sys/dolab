// World Heritage (PRD 4.6, H1 and H2; phase 6, notice #210): the countries in alphabetical order,
// found by name, and a country's dress with its sources, in both languages. Runs against the real
// API, which reads the reviewed files in services/api/app/heritage.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en, fill } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-heritage-${Date.now()}@example.com`;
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

test("browse the countries, find one by name, and read its dress with its sources", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByRole("heading", { level: 1, name: ar.wardrobe.title }).waitFor();

  await page.getByRole("navigation", { name: ar.nav.main }).getByRole("link", { name: ar.nav.heritage }).click();
  await page.getByRole("heading", { level: 1, name: ar.heritage.title }).waitFor();
  const rows = page.locator(".heritage-row");
  await rows.first().waitFor();
  const total = await rows.count();
  assert.ok(total >= 24, `${total} countries`);
  // H1: alphabetical in the page's language, none put first.
  const names = await page.locator(".heritage-country").allTextContents();
  assert.deepEqual(names, [...names].sort((a, b) => a.localeCompare(b, "ar")));
  await page.screenshot({ path: `${SHOTS}/heritage-ar.png`, fullPage: true });

  await page.fill("#heritage-search", "السودان");
  await page.getByText(fill(ar.heritage.shown, { shown: 2, total }), { exact: false }).waitFor();
  await page.fill("#heritage-search", "لا يوجد");
  await page.getByText(ar.heritage.none).waitFor();
  await page.fill("#heritage-search", "اثيوبيا");
  await page.getByRole("link", { name: /إثيوبيا/ }).click();

  await page.getByRole("heading", { level: 1, name: "إثيوبيا" }).waitFor();
  const dress = page.locator(".heritage-dress").first();
  await dress.getByRole("heading", { level: 2, name: "الكميس الحبشي" }).waitFor();
  for (const label of [ar.heritage.origin, ar.heritage.occasions, ar.heritage.howToWear, ar.heritage.sources]) {
    await dress.getByText(label, { exact: true }).waitFor();
  }
  const links = dress.locator(".heritage-sources a");
  assert.ok((await links.count()) >= 1);
  for (const href of await links.evaluateAll((all) => all.map((a) => (a as HTMLAnchorElement).href))) {
    assert.match(href, /^https:\/\//);
    assert.doesNotMatch(href, /wikipedia/);
  }
  await page.screenshot({ path: `${SHOTS}/heritage-country-ar.png`, fullPage: true });

  // Sudan has a dress for men and one for women; in English, the same page.
  await page.goto(`${WEB}/en/heritage/SD`);
  await page.getByRole("heading", { level: 1, name: "Sudan" }).waitFor();
  await page.locator(".heritage-dress").nth(1).waitFor();
  assert.equal(await page.locator(".heritage-dress").count(), 2);
  await page.getByRole("link", { name: en.heritage.back }).click();
  await page.getByRole("heading", { level: 1, name: en.heritage.title }).waitFor();

  // A country with nothing yet (Antarctica) says so.
  await page.goto(`${WEB}/en/heritage/AQ`);
  await page.getByText(en.heritage.notFound).waitFor();
  const expected = ["console: Failed to load resource: the server responded with a status of 404 (Not Found)"];
  assert.deepEqual(problems.filter((p) => !expected.includes(p)), []);
});
