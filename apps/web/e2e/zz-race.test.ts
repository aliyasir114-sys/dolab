/** DIAGNOSTIC ONLY (notice #92), removed before review: does a refresh lost on the way back log the visitor out? */
import { test } from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";

test("a refresh whose answer never reaches the browser ends the session", async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();
  try {
    await page.goto(`${WEB}/en/sign-up`);
    await page.getByRole("heading", { level: 1, name: en.auth.signUpTitle }).waitFor();
    await page.fill("#email", `race-${Date.now()}@example.com`);
    await page.fill("#password", "a-long-test-password");
    await page.click("button[type=submit]");
    await page.waitForURL(/\/en\/wardrobe$/);
    // The server rotates the refresh token, but its answer (with the new cookie) is lost, as when
    // the visitor moves on while the request is in flight.
    let lost = 0;
    await page.route("**/api/session/refresh", async (route) => {
      if (lost === 0) {
        lost += 1;
        await route.fetch(); // reaches the API: the token is rotated
        await route.abort();
        return;
      }
      await route.continue();
    });
    await page.goto(`${WEB}/en/wardrobe/new`); // restore: refresh rotated, answer lost
    await page.waitForTimeout(2000);
    await page.goto(`${WEB}/en/wardrobe/new`); // restore again with the old cookie
    await page.waitForTimeout(3000);
    console.log(`RACE lost=${lost} url=${page.url()} h1=${JSON.stringify(await page.locator("h1").allInnerTexts())}`);
    assert.ok(lost === 1);
  } finally {
    await browser.close();
  }
});
