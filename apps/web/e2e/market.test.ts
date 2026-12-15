// Phase 4, part 4b: an item goes from the wardrobe to the market through the full cycle (send,
// automatic check, a reviewer's approval, the seller's confirmation), is found by search, and is
// withdrawn (docs/proposals/phase-4-market.md). Runs against the real API with the market open
// and REVIEWER as its one reviewer (.github/workflows/web.yml).
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const SELLER = `e2e-market-${Date.now()}@example.com`;
const REVIEWER = "e2e-market-reviewer@example.com";
const PASSWORD = "a-long-test-password";
const TITLE = `قميص كحلي ${Date.now()}`;

let browser: Browser;
const problems: string[] = [];

async function newPage(): Promise<{ context: BrowserContext; page: Page }> {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().includes("403")) problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
  return { context, page };
}

async function signUpOrIn(page: Page, email: string) {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", email);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  const taken = page.getByText(ar.auth.emailTaken);
  const wardrobe = page.getByRole("heading", { level: 1, name: ar.wardrobe.title });
  await taken.or(wardrobe).first().waitFor();
  if (await taken.isVisible()) {
    // The reviewer's account is shared by reruns against the same database.
    await page.goto(`${WEB}/ar/sign-in`);
    await page.fill("#email", email);
    await page.fill("#password", PASSWORD);
    await page.click("button[type=submit]");
    await wardrobe.waitFor();
  }
}

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
});

test("sell, review, confirm, find and withdraw a listing", async () => {
  const { page: seller } = await newPage();
  await signUpOrIn(seller, SELLER);

  // The market link shows, because the market is open.
  await seller.getByRole("navigation", { name: ar.nav.main }).getByRole("link", { name: ar.nav.market }).waitFor();

  await seller.goto(`${WEB}/ar/wardrobe/new`);
  await seller.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await seller.fill("#name", TITLE);
  await seller.fill("#category", "قميص");
  await seller.fill("#primaryColor", "كحلي");
  await seller.click("button[type=submit]");
  await seller.waitForURL(/\/ar\/wardrobe$/);
  await seller.locator("a.item-link").first().click();
  await seller.getByRole("heading", { level: 1, name: TITLE }).waitFor();

  await seller.getByRole("link", { name: ar.market.sell }).click();
  await seller.getByRole("heading", { level: 1, name: ar.market.sellTitle }).waitFor();
  // Checked here first.
  await seller.fill("#price", "0");
  await seller.getByRole("button", { name: ar.market.send }).click();
  await seller.locator("#price-error").getByText(ar.market.priceError).waitFor();
  await seller.fill("#title", TITLE);
  await seller.fill("#price", "1500");
  await seller.fill("#currency", "ssp");
  await seller.fill("#size", "L");
  await seller.getByRole("button", { name: ar.market.send }).click();
  await seller.getByRole("heading", { level: 1, name: TITLE }).waitFor();
  await seller.getByText(ar.market.steps.auto_checked).waitFor();
  await seller.screenshot({ path: `${SHOTS}/market-listing-waiting-ar.png`, fullPage: true });

  // The reviewer approves it.
  const { page: reviewer } = await newPage();
  await signUpOrIn(reviewer, REVIEWER);
  await reviewer.goto(`${WEB}/ar/market/review`);
  await reviewer.getByRole("heading", { level: 1, name: ar.market.review }).waitFor();
  const row = reviewer.locator(".review-row", { hasText: TITLE });
  await row.waitFor();
  // A rejection needs a reason; the empty one is refused here.
  await row.getByRole("button", { name: ar.market.reject }).click();
  await row.getByText(ar.market.rejectReasonNeeded).waitFor();
  await reviewer.screenshot({ path: `${SHOTS}/market-review-ar.png`, fullPage: true });
  await row.getByRole("button", { name: ar.market.approve }).click();
  await reviewer.getByRole("status").getByText(ar.market.approved).waitFor();
  await row.waitFor({ state: "detached" });

  // Not in the market until the seller confirms.
  await reviewer.goto(`${WEB}/ar/market`);
  await reviewer.getByRole("heading", { level: 1, name: ar.market.title }).waitFor();
  await reviewer.fill("#q", TITLE);
  await reviewer.getByRole("button", { name: ar.market.find }).click();
  await reviewer.getByText(ar.market.none).waitFor();

  await seller.reload();
  await seller.getByText(ar.market.steps.content_reviewed).waitFor();
  await seller.getByRole("button", { name: ar.market.confirm }).click();
  await seller.getByRole("status").getByText(ar.market.confirmed).waitFor();
  await seller.getByText(ar.market.steps.published).waitFor();

  // Found by a buyer, in English, with no step and no seller controls.
  await reviewer.goto(`${WEB}/en/market`);
  await reviewer.getByRole("heading", { level: 1, name: en.market.title }).waitFor();
  await reviewer.fill("#q", TITLE);
  await reviewer.selectOption("#type", "shirt");
  await reviewer.getByRole("button", { name: en.market.find }).click();
  const card = reviewer.locator(".listing-card", { hasText: TITLE });
  await card.waitFor();
  assert.equal(await card.locator(".listing-step").count(), 0);
  await reviewer.screenshot({ path: `${SHOTS}/market-search-en.png`, fullPage: true });
  await card.click();
  await reviewer.getByRole("heading", { level: 1, name: TITLE }).waitFor();
  await reviewer.getByText(en.market.contactSoon).waitFor();
  assert.equal(await reviewer.getByRole("button", { name: en.market.withdraw }).count(), 0);

  // The seller withdraws it, and the item is available again.
  await seller.getByRole("button", { name: ar.market.withdraw }).click();
  const dialog = seller.getByRole("dialog", { name: ar.market.withdrawTitle });
  await dialog.getByRole("button", { name: ar.market.withdraw }).click();
  await seller.getByRole("status").getByText(ar.market.withdrawn).waitFor();
  await seller.goto(`${WEB}/ar/market/mine`);
  await seller.locator(".listing-card", { hasText: TITLE }).getByText(ar.market.steps.withdrawn).waitFor();

  assert.deepEqual(problems, []);
});
