// Phase 4f: the admin panel (PRD X1; notice #176). Runs against the real API with ADMIN in its
// DOLAB_ADMINS (.github/workflows/web.yml): an admin finds the panel from their profile, sees the
// counts and the list of accounts and searches it; anyone else is told the page is for admins.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en, fill } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const ADMIN = "e2e-admin@example.com";
const SOMEONE = `e2e-admin-other-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";

let browser: Browser;
const problems: string[] = [];

async function newPage(): Promise<Page> {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`script: ${e.message}`));
  page.on("response", (r) => {
    if (r.status() >= 400) problems.push(`http: ${r.request().method()} ${new URL(r.url()).pathname} ${r.status()}`);
  });
  return page;
}

/** Drop the problems that a step expects, once each. */
function expect(before: number, expected: string[]) {
  const later = problems.splice(before);
  const left = [...expected];
  for (const p of later) {
    const i = left.indexOf(p);
    if (i >= 0) left.splice(i, 1);
    else problems.push(p);
  }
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
    // A rerun against the same database: the admin's account is already there.
    expect(before, ["http: POST /v1/auth/register 409",
      "console: Failed to load resource: the server responded with a status of 409 (Conflict)"]);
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

test("only an admin sees the panel", async () => {
  const someone = await newPage();
  await signUpOrIn(someone, SOMEONE);
  await someone.goto(`${WEB}/ar/profile`);
  await someone.getByRole("heading", { level: 1, name: ar.profile.title }).waitFor();
  assert.equal(await someone.getByRole("heading", { level: 2, name: ar.admin.link }).count(), 0);
  const before = problems.length;
  await someone.goto(`${WEB}/ar/admin`);
  await someone.getByText(ar.admin.adminOnly).waitFor();
  expect(before, ["http: GET /v1/admin/overview 403",
    "console: Failed to load resource: the server responded with a status of 403 (Forbidden)"]);
  assert.equal(await someone.getByRole("navigation", { name: ar.admin.sections }).count(), 0);
});

test("an admin sees the counts and the list of accounts, and searches it", async () => {
  const admin = await newPage();
  await signUpOrIn(admin, ADMIN);
  await admin.goto(`${WEB}/ar/profile`);
  await admin.getByRole("heading", { level: 2, name: ar.admin.link }).waitFor();
  await admin.getByRole("link", { name: ar.admin.link }).click();
  await admin.getByRole("heading", { level: 1, name: ar.admin.title }).waitFor();
  const nav = admin.getByRole("navigation", { name: ar.admin.sections });
  for (const name of [ar.admin.overview, ar.admin.users, ar.admin.review, ar.admin.reports]) {
    await nav.getByRole("link", { name }).waitFor();
  }
  for (const label of [ar.admin.usersTotal, ar.admin.waiting, ar.admin.openReports, ar.admin.donationsCount]) {
    await admin.locator(".stat-label", { hasText: label }).first().waitFor();
  }
  await admin.getByText(ar.admin.storesLater).waitFor();
  const total = Number(await admin.locator(".stat-card", { hasText: ar.admin.usersTotal }).locator(".stat-value").textContent());
  assert.ok(total >= 2, `at least the admin and the other account (${total})`);
  await admin.screenshot({ path: `${SHOTS}/admin-overview-ar.png`, fullPage: true });

  await nav.getByRole("link", { name: ar.admin.users }).click();
  await admin.getByRole("heading", { level: 1, name: ar.admin.users }).waitFor();
  await admin.locator(".admin-user-email", { hasText: ADMIN }).waitFor();
  await admin.fill("#admin-search", SOMEONE.toUpperCase());
  await admin.getByRole("button", { name: ar.admin.searchButton }).click();
  // The list is replaced once the search answers: one account, the other one.
  await admin.getByText(fill(ar.admin.shown, { from: 1, to: 1, total: 1 })).waitFor();
  const rows = admin.locator(".admin-user");
  assert.equal(await rows.count(), 1);
  await rows.filter({ hasText: SOMEONE }).waitFor();
  await admin.screenshot({ path: `${SHOTS}/admin-users-ar.png`, fullPage: true });
  await admin.fill("#admin-search", "nobody-has-this-address");
  await admin.getByRole("button", { name: ar.admin.searchButton }).click();
  await admin.getByText(ar.admin.noUsers).waitFor();

  // The review queue is one of the panel's sections: an admin reviews the market too.
  await nav.getByRole("link", { name: ar.admin.review }).click();
  await admin.getByRole("heading", { level: 1, name: ar.market.review }).waitFor();
  assert.equal(await admin.getByText(ar.market.reviewOnly).count(), 0);

  await admin.goto(`${WEB}/en/admin`);
  await admin.getByRole("heading", { level: 1, name: en.admin.title }).waitFor();
  await admin.locator(".stat-label", { hasText: en.admin.usersTotal }).waitFor();
  await admin.screenshot({ path: `${SHOTS}/admin-overview-en.png`, fullPage: true });
});

test("no console errors or failed requests", () => {
  assert.deepEqual(problems, []);
});
