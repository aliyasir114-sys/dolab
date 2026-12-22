// Phase 4, part 4b: an item goes from the wardrobe to the market through the full cycle (send,
// automatic check, a reviewer's approval, the seller's confirmation), is found by search, and is
// withdrawn. Part 4d: a buyer writes to the seller, reports the listing and orders it; the seller
// answers, accepts and completes the sale; the buyer rates the seller
// (docs/proposals/phase-4-market.md). Runs against the real API with the market open
// and REVIEWER as its one reviewer (.github/workflows/web.yml).
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type Page } from "playwright";
import { ar, en, fill } from "../lib/i18n/messages.ts";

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
    if (m.type() === "error") problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
  // Which request failed: the browser's console line does not say.
  page.on("response", (r) => {
    if (r.status() >= 400) problems.push(`http: ${r.request().method()} ${new URL(r.url()).pathname} ${r.status()}`);
  });
  return { context, page };
}

async function signUpOrIn(page: Page, email: string) {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", email);
  await page.fill("#password", PASSWORD);
  const before = problems.length;
  await page.click("button[type=submit]");
  const taken = page.getByText(ar.auth.emailTaken);
  const wardrobe = page.getByRole("heading", { level: 1, name: ar.wardrobe.title });
  await taken.or(wardrobe).first().waitFor();
  if (await taken.isVisible()) {
    // The reviewer's account is shared by the scenarios and by reruns against the same database, so
    // the sign-up's 409 is expected here and is not a problem.
    const expected = new Set(["http: POST /v1/auth/register 409",
      "console: Failed to load resource: the server responded with a status of 409 (Conflict)"]);
    const later = problems.splice(before);
    problems.push(...later.filter((p) => !expected.has(p)));
    await page.goto(`${WEB}/ar/sign-in`);
    await page.fill("#email", email);
    await page.fill("#password", PASSWORD);
    await page.click("button[type=submit]");
    await wardrobe.waitFor();
  }
  await chooseCountry(page);
}

// Part 4e: the market works in each person's own country, chosen on their first visit. Every
// account here is in South Sudan, so all of them see each other's listings.
let countryShot = false;
async function chooseCountry(page: Page) {
  await page.goto(`${WEB}/ar/market`);
  const form = page.getByRole("heading", { level: 2, name: ar.market.countryTitle });
  const results = page.locator(".listing-grid").or(page.getByText(ar.market.none));
  await form.or(results).first().waitFor();
  if (await form.isVisible()) {
    if (!countryShot) {
      await page.screenshot({ path: `${SHOTS}/market-country-ar.png`, fullPage: true });
      countryShot = true;
    }
    await page.selectOption("#country", "SS");
    await page.getByRole("button", { name: ar.market.countrySave }).click();
  }
  await results.first().waitFor();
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

  // While it is listed the item takes no new photo, and its page says why (phase 4h).
  const listingUrl = seller.url();
  await seller.goto(`${WEB}/ar/wardrobe`);
  await seller.locator("a.item-link", { hasText: TITLE }).click();
  await seller.getByText(ar.itemPage.photosListed).waitFor();
  assert.equal(await seller.locator("#add-photos").count(), 0);
  await seller.goto(listingUrl);
  await seller.getByText(ar.market.steps.auto_checked).waitFor();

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
  await reviewer.getByRole("button", { name: en.market.buy, exact: true }).waitFor();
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

/** Lists a new item, has the reviewer approve it and the seller confirm it; answers the listing's address. */
async function publish(seller: Page, reviewer: Page, title: string): Promise<string> {
  await seller.goto(`${WEB}/ar/wardrobe/new`);
  await seller.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await seller.fill("#name", title);
  await seller.fill("#category", "قميص");
  await seller.click("button[type=submit]");
  await seller.waitForURL(/\/ar\/wardrobe$/);
  await seller.locator("a.item-link", { hasText: title }).click();
  await seller.getByRole("heading", { level: 1, name: title }).waitFor();
  await seller.getByRole("link", { name: ar.market.sell }).click();
  await seller.getByRole("heading", { level: 1, name: ar.market.sellTitle }).waitFor();
  await seller.fill("#title", title);
  await seller.fill("#price", "900");
  await seller.fill("#currency", "SSP");
  await seller.getByRole("button", { name: ar.market.send }).click();
  await seller.getByRole("heading", { level: 1, name: title }).waitFor();

  await reviewer.goto(`${WEB}/ar/market/review`);
  const row = reviewer.locator(".review-row", { hasText: title });
  await row.getByRole("button", { name: ar.market.approve }).click();
  await reviewer.getByRole("status").getByText(ar.market.approved).waitFor();

  await seller.reload();
  await seller.getByRole("button", { name: ar.market.confirm }).click();
  await seller.getByText(ar.market.steps.published).waitFor();
  return seller.url();
}

test("write to the seller, report, order, complete and rate", async () => {
  const stamp = Date.now();
  const title = `فستان ${stamp}`;
  const { page: seller } = await newPage();
  await signUpOrIn(seller, `e2e-seller-${stamp}@example.com`);
  const { page: reviewer } = await newPage();
  await signUpOrIn(reviewer, REVIEWER);
  const listing = await publish(seller, reviewer, title);

  // A buyer writes to the seller, reports the listing, and asks to buy it.
  const { page: buyer } = await newPage();
  await signUpOrIn(buyer, `e2e-buyer-${stamp}@example.com`);
  await buyer.goto(listing);
  await buyer.getByRole("heading", { level: 1, name: title }).waitFor();
  await buyer.getByText(ar.market.noRatings).waitFor();
  await buyer.getByRole("button", { name: ar.market.sendMessage, exact: true }).click();
  await buyer.getByText(ar.market.messageRequired).waitFor();
  await buyer.fill("#message", "هل المقاس مناسب لطول 170؟");
  await buyer.getByRole("button", { name: ar.market.sendMessage, exact: true }).click();
  await buyer.getByText(ar.market.messageSent).waitFor();

  await buyer.locator(".listing-report summary").click();
  await buyer.selectOption("#report-reason", "duplicate");
  await buyer.getByRole("button", { name: ar.market.reportSend }).click();
  await buyer.getByText(ar.market.reported).waitFor();

  await buyer.fill("#note", "أستلمها يوم السبت");
  await buyer.getByRole("button", { name: ar.market.buy, exact: true }).click();
  await buyer.getByText(ar.market.ordered).waitFor();
  await buyer.screenshot({ path: `${SHOTS}/market-buyer-ar.png`, fullPage: true });

  // The reviewer keeps the listing.
  await reviewer.goto(`${WEB}/ar/market/reports`);
  await reviewer.getByRole("heading", { level: 1, name: ar.market.reports }).waitFor();
  const report = reviewer.locator(".review-row", { hasText: title });
  await report.getByText(fill(ar.market.reportOf, { reason: ar.market.reasons.duplicate })).waitFor();
  await report.getByRole("button", { name: ar.market.dismiss }).click();
  await reviewer.getByRole("status").getByText(ar.market.dismissed).waitFor();

  // The seller reads the message and answers, in English.
  await seller.goto(`${WEB}/en/market`);
  await seller.getByRole("link", { name: fill(en.market.messagesLink, { count: 1 }) }).click();
  await seller.locator(".conversation-row", { hasText: title }).click();
  await seller.getByText("هل المقاس مناسب لطول 170؟").waitFor();
  await seller.fill("#message", "Yes, it fits.");
  await seller.getByRole("button", { name: en.market.sendMessage, exact: true }).click();
  await seller.locator(".message[data-mine=true]", { hasText: "Yes, it fits." }).waitFor();
  await seller.screenshot({ path: `${SHOTS}/market-conversation-en.png`, fullPage: true });

  // The seller accepts the order, then completes the sale.
  await seller.goto(`${WEB}/ar/market/orders`);
  await seller.getByRole("button", { name: ar.market.selling }).click();
  const order = seller.locator(".order-row", { hasText: title });
  await order.getByText(fill(ar.market.orderNote, { note: "أستلمها يوم السبت" })).waitFor();
  await order.getByRole("button", { name: ar.market.actions.accept }).click();
  await seller.getByRole("status").getByText(ar.market.actionDone.accept).waitFor();
  await order.getByRole("button", { name: ar.market.actions.complete }).click();
  const dialog = seller.getByRole("dialog", { name: ar.market.completeTitle });
  await dialog.getByRole("button", { name: ar.market.actions.complete }).click();
  await seller.getByRole("status").getByText(ar.market.actionDone.complete).waitFor();
  await order.getByText(ar.market.orderStates.completed).waitFor();
  await seller.goto(`${WEB}/ar/market/mine`);
  await seller.locator(".listing-card", { hasText: title }).getByText(ar.market.steps.sold).waitFor();

  // The buyer rates the seller.
  await buyer.goto(`${WEB}/ar/market/orders`);
  const bought = buyer.locator(".order-row", { hasText: title });
  await bought.getByText(ar.market.orderStates.completed).waitFor();
  await bought.getByRole("button", { name: ar.market.saveRating }).click();
  await bought.getByText(ar.market.starsNeeded).waitFor();
  await bought.locator(".chip", { hasText: fill(ar.market.starsOf, { stars: 5 }) }).click();
  await bought.getByRole("button", { name: ar.market.saveRating }).click();
  await bought.getByText(ar.market.ratingSaved).waitFor();
  await bought.getByText(fill(ar.market.yourRating, { stars: 5 })).waitFor();
  await buyer.screenshot({ path: `${SHOTS}/market-orders-ar.png`, fullPage: true });

  assert.deepEqual(problems, []);
});

// Part 4g: an item whose type is typed by hand, not picked from the quick list, is not rejected
// by the machine. Its seller is told a person will check it; the reviewer sees it marked, with
// the typed type, and rejects it with a reason the seller then sees.
test("an item the automatic check cannot vouch for goes to the reviewer, marked", async () => {
  const flaggedTitle = `ساعة حائط ${Date.now()}`;
  const typed = `ديكور ${Date.now()}`;
  const { page: seller } = await newPage();
  await signUpOrIn(seller, `e2e-market-flag-${Date.now()}@example.com`);
  await seller.goto(`${WEB}/ar/wardrobe/new`);
  await seller.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await seller.fill("#name", flaggedTitle);
  await seller.fill("#category", typed);
  await seller.click("button[type=submit]");
  await seller.waitForURL(/\/ar\/wardrobe$/);
  await seller.locator("a.item-link", { hasText: flaggedTitle }).click();
  await seller.getByRole("heading", { level: 1, name: flaggedTitle }).waitFor();
  await seller.getByRole("link", { name: ar.market.sell }).click();
  await seller.getByRole("heading", { level: 1, name: ar.market.sellTitle }).waitFor();
  await seller.fill("#title", flaggedTitle);
  await seller.fill("#price", "200");
  await seller.fill("#currency", "ssp");
  await seller.getByRole("button", { name: ar.market.send }).click();
  await seller.getByRole("heading", { level: 1, name: flaggedTitle }).waitFor();
  await seller.getByText(ar.market.steps.auto_checked).waitFor();
  await seller.getByText(ar.market.flaggedForSeller).waitFor();

  const { page: reviewer } = await newPage();
  await signUpOrIn(reviewer, REVIEWER);
  await reviewer.goto(`${WEB}/ar/market/review`);
  await reviewer.getByRole("heading", { level: 1, name: ar.market.review }).waitFor();
  const row = reviewer.locator(".review-row", { hasText: flaggedTitle });
  await row.getByText(fill(ar.market.reviewFlag, { type: typed })).waitFor();
  await reviewer.screenshot({ path: `${SHOTS}/market-review-flagged-ar.png`, fullPage: true });
  await row.getByLabel(ar.market.rejectReason).fill("ليست ملابس");
  await row.getByRole("button", { name: ar.market.reject }).click();
  await reviewer.getByRole("status").getByText(ar.market.rejected).waitFor();

  await seller.reload();
  await seller.getByText(ar.market.steps.rejected).waitFor();
  await seller.getByText(fill(ar.market.reason, { reason: "ليست ملابس" })).waitFor();
  assert.equal(await seller.getByText(ar.market.flaggedForSeller).count(), 0);
  assert.deepEqual(problems, []);
});
