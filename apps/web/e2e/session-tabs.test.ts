/**
 * Two tabs refreshing the session at once (notice #142; WORKLOG "Next", review 2026-11-22).
 *
 * Every tab keeps its own session and they all share the HttpOnly refresh cookie. When two tabs
 * open together, each restores its session with that cookie. The server rotates the refresh token
 * for the first; if the second arrives with the same, now used, token, the server takes it for a
 * stolen copy and ends the whole sign-in (#20): the user is signed out of every tab. The site
 * must refresh one tab at a time (navigator.locks), so each tab sends the cookie the one before
 * it renewed.
 *
 * To make the overlap certain, every refresh request is held for a moment before it reaches the
 * site's server, so two tabs opened together are both waiting at the same time.
 */
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { chromium, type Browser, type BrowserContext, type Page } from "playwright";
import { ar } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const EMAIL = `tabs-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";
const HOLD_MS = 1500;

let browser: Browser;
let context: BrowserContext;
const problems: string[] = [];
let refreshes = 0;

before(async () => {
  browser = await chromium.launch();
  context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
});

after(async () => {
  await browser?.close();
});

function watch(page: Page, name: string) {
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(`${name} console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`${name} script: ${e.message}`));
}

/**
 * "signed-in" once the wardrobe summary has loaded: it appears only after an API call with a
 * valid token (the page's title shows before the session is restored, so it proves nothing).
 * "sign-in" when the page was sent to sign in because the session could not be restored.
 */
async function outcome(page: Page): Promise<"signed-in" | "sign-in"> {
  const summary = page.locator(".wardrobe-aside p.muted").filter({ hasText: /\S/ });
  const signIn = page.getByRole("heading", { level: 1, name: ar.auth.signInTitle });
  await summary.or(signIn).first().waitFor({ timeout: 30_000 });
  return (await signIn.isVisible()) ? "sign-in" : "signed-in";
}

test("two tabs opened at the same moment both stay signed in, and the sign-in survives", async () => {
  const first = await context.newPage();
  await first.goto(`${WEB}/ar/sign-up`);
  await first.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await first.fill("#email", EMAIL);
  await first.fill("#password", PASSWORD);
  await first.click("button[type=submit]");
  await first.waitForURL(/\/ar\/wardrobe$/);
  assert.equal(await outcome(first), "signed-in");
  // Watched from here on: the scenario itself must not produce a single error.
  watch(first, "first");

  // From here, hold every refresh before it reaches the site's server.
  await context.route("**/api/session/refresh", async (route) => {
    refreshes += 1;
    await new Promise((resolve) => setTimeout(resolve, HOLD_MS));
    await route.continue();
  });

  // Two new tabs at the same moment: each restores its session from the shared cookie.
  const [second, third] = await Promise.all([context.newPage(), context.newPage()]);
  watch(second, "second");
  watch(third, "third");
  await Promise.all([second.goto(`${WEB}/ar/wardrobe`), third.goto(`${WEB}/ar/wardrobe`)]);
  const landed = await Promise.all([outcome(second), outcome(third)]);
  assert.deepEqual(landed, ["signed-in", "signed-in"], "both new tabs keep the session");
  assert.equal(refreshes, 2, "each new tab refreshed once");

  // The sign-in itself survived: a fresh load of the first tab restores it from the cookie.
  await context.unroute("**/api/session/refresh");
  await first.reload();
  assert.equal(await outcome(first), "signed-in", "the first tab is still signed in after a reload");

  assert.deepEqual(problems, []);
});
