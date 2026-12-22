// Finding items in the wardrobe (PRD W9): words in the name or type, a type and a colour, together
// with the status filter. Runs against the real API.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en, fill, plural } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const ITEMS = [["جلابية الجمعة", "جلابية", "أبيض"], ["قميص العمل", "قميص", "أبيض"], ["Navy shirt", "Shirt", "navy"]];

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

/** Waits until the list holds exactly these items, in any order. */
async function shown(...names: string[]) {
  await page.waitForFunction((want) => {
    const have = Array.from(document.querySelectorAll(".item-name"), (h) => h.textContent ?? "").sort();
    return JSON.stringify(have) === JSON.stringify(want);
  }, [...names].sort());
}

test("search by words, type and colour, with the status, and clear it", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", `e2e-search-${Date.now()}@example.com`);
  await page.fill("#password", "a-long-test-password");
  await page.click("button[type=submit]");
  // Nothing to search in an empty wardrobe.
  await page.getByText(ar.wardrobe.empty).waitFor();
  await page.getByRole("search").waitFor({ state: "detached" });
  for (const [name, category, colour] of ITEMS) {
    await page.goto(`${WEB}/ar/wardrobe/new`);
    await page.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
    await page.fill("#name", name);
    await page.fill("#category", category);
    await page.fill("#primaryColor", colour);
    await page.click("button[type=submit]");
    await page.waitForURL(/\/ar\/wardrobe$/);
  }
  const [jalabiya, work, navy] = ITEMS.map(([name]) => name);
  await shown(jalabiya, work, navy);

  await page.getByLabel(ar.wardrobe.q).fill("الجمعة");
  await shown(jalabiya);
  await page.getByRole("status").getByText(fill(ar.wardrobe.found, { items: plural(ar.wardrobe.itemCount, 1, "ar") })).waitFor();
  await page.screenshot({ path: `${SHOTS}/wardrobe-search-ar.png`, fullPage: true });

  // The type matches its name in either language, and joins the words already there.
  await page.getByLabel(ar.wardrobe.type, { exact: true }).selectOption("shirt");
  await page.getByText(ar.wardrobe.noneFound).waitFor();
  await page.getByRole("button", { name: ar.wardrobe.clearSearch }).click();
  await shown(jalabiya, work, navy);
  assert.equal(await page.inputValue("#q"), "");

  await page.goto(`${WEB}/en/wardrobe`);
  await shown(jalabiya, work, navy);
  await page.getByLabel(en.wardrobe.type, { exact: true }).selectOption("shirt");
  await shown(work, navy);
  await page.getByLabel(en.wardrobe.colour, { exact: true }).selectOption("white");
  await shown(work);
  await page.getByRole("button", { name: en.status.laundry, exact: true }).click();
  await page.getByText(en.wardrobe.noneFound).waitFor();
  await page.getByRole("button", { name: en.wardrobe.all, exact: true }).click();
  await shown(work);
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.screenshot({ path: `${SHOTS}/wardrobe-search-en-desktop.png`, fullPage: true });

  assert.deepEqual(problems, []);
});
