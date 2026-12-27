// The DOLAB team (notice #206): an admin gives an account the market reviewer role from the
// admin panel, the account then reviews the market, and the admin takes the role back. Runs
// against the real API with ADMIN in its DOLAB_ADMINS and the market open (.github/workflows/web.yml).
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en, fill } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const ADMIN = "e2e-team-admin@example.com";
const MEMBER = `e2e-team-member-${Date.now()}@example.com`;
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
  return page;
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
    // A rerun against the same database: the admin's account is already there.
    problems.length = 0;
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

test("an admin adds a market reviewer to the team, who then reviews, and takes the role back", async () => {
  const member = await newPage();
  await signUpOrIn(member, MEMBER);
  const admin = await newPage();
  await signUpOrIn(admin, ADMIN);

  await admin.goto(`${WEB}/ar/admin/team`);
  await admin.getByRole("heading", { level: 1, name: ar.admin.team }).waitFor();
  await admin.getByRole("navigation", { name: ar.admin.sections }).getByRole("link", { name: ar.admin.team }).waitFor();
  // The admin from the server's settings is listed, and cannot be removed here.
  const byEmail = (email: string) => admin.locator(".admin-user").filter({
    has: admin.locator(".admin-user-email").getByText(email, { exact: true }),
  });
  const self = byEmail(ADMIN);
  await self.getByText(ar.admin.teamFromServer).waitFor();
  assert.equal(await self.getByRole("button", { name: ar.admin.teamRemove }).count(), 0);

  // An address with no account is refused, with what to do.
  await admin.fill("#team-email", "nobody-here@example.com");
  await admin.getByRole("button", { name: ar.admin.teamAddButton }).click();
  await admin.getByText(ar.admin.teamNoAccount).waitFor();
  problems.length = 0; // the expected 404

  await admin.fill("#team-email", MEMBER);
  await admin.selectOption("#team-role", "market_reviewer");
  await admin.getByText(ar.admin.roleHints.market_reviewer).waitFor();
  await admin.getByRole("button", { name: ar.admin.teamAddButton }).click();
  await admin.getByRole("status").getByText(ar.admin.teamAdded).waitFor();
  const row = byEmail(MEMBER);
  await row.getByText(ar.admin.roles.market_reviewer).waitFor();
  await row.getByText(ar.admin.teamGivenBy, { exact: false }).waitFor();
  await row.locator("bdi").getByText(ADMIN, { exact: true }).waitFor();
  await admin.screenshot({ path: `${SHOTS}/team-ar.png`, fullPage: true });

  // The member now sees the review queue in the market (a fresh page asks the server again).
  await member.goto(`${WEB}/ar/market`);
  await member.getByRole("heading", { level: 1, name: ar.market.title }).waitFor();
  // A new account chooses its country first (phase 4e).
  await member.getByRole("heading", { level: 2, name: ar.market.countryTitle }).waitFor();
  await member.selectOption("#country", "SS");
  await member.getByRole("button", { name: ar.market.countrySave }).click();
  await member.getByRole("link", { name: fill(ar.market.reviewLink, { count: 0 }), exact: false }).or(
    member.locator(`a[href="/ar/market/review"]`)).first().waitFor();

  // Taken back after a confirmation.
  await row.getByRole("button", { name: ar.admin.teamRemove }).click();
  await admin.getByRole("dialog", { name: ar.admin.teamRemoveTitle }).getByRole("button", { name: ar.admin.teamRemove }).click();
  await admin.getByRole("status").getByText(ar.admin.teamRemoved).waitFor();
  await row.waitFor({ state: "detached" });

  // English.
  await admin.goto(`${WEB}/en/admin/team`);
  await admin.getByRole("heading", { level: 1, name: en.admin.team }).waitFor();
  await admin.getByText(en.admin.teamFromServer).first().waitFor();

  // Someone who is not an admin is told the page is for admins.
  await member.goto(`${WEB}/ar/admin/team`);
  await member.getByText(ar.admin.adminOnly).waitFor();
  problems.splice(0, problems.length, ...problems.filter((p) => !/403/.test(p)));

  assert.deepEqual(problems, []);
});
