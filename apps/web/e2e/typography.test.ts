/**
 * Type and layout of every screen with the real WOFF2 fonts, in Chromium, in Arabic and English,
 * at 320 px (WCAG 1.4.10 reflow), 640 px (the layout of 1280 px at 200% zoom; not real browser
 * zoom) and 1280 px. Its own account, so it does not depend on the other e2e files.
 *
 * For each screen: the page's font files are loaded; no text is drawn with a system font (Chromium
 * reports the font that drew each element, CDP CSS.getPlatformFontsForNode); <title> and
 * <html lang dir> are in the page's language; and e2e/text-layout.ts finds nothing (no sideways
 * scrolling, no text outside the screen or its box, nothing clipped, controls on one line,
 * running text at most 80 characters per line). Every finding is written to typography.json in
 * the screenshots folder and printed, then the test fails if there is any.
 */
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type CDPSession, type Page } from "playwright";
import { ar, en, type AppLocale } from "../lib/i18n/messages.ts";
import { measureText, type TextFinding } from "./text-layout.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-type-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";
const WIDTHS = [320, 640, 1280];
const MAX_CHARS = 80;
const M = { ar, en };
// Long on purpose: the item name is the page title of the item page and wraps on the phone.
const ITEM_NAME = "جلابية سودانية بيضاء بتطريز يدوي على الياقة والأكمام";

let browser: Browser;
let context: BrowserContext;
let page: Page;
let cdp: CDPSession;
let itemPath = "";
type Finding = TextFinding & { screen: string; locale: AppLocale; width: number };
const findings: Finding[] = [];
const checked: string[] = [];

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
  context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  page = await context.newPage();
  cdp = await context.newCDPSession(page);
  await cdp.send("DOM.enable");
  await cdp.send("CSS.enable");
});

after(async () => {
  await browser?.close();
});

/** Which font drew each element that has text of its own; anything not from the page's files. */
async function systemFonts(): Promise<TextFinding[]> {
  const count = await page.evaluate(() => {
    let n = 0;
    for (const el of document.body.querySelectorAll("*")) {
      if (el.closest("script, style, select")) continue;
      if ([...el.childNodes].some((c) => c.nodeType === Node.TEXT_NODE && c.textContent!.trim())) {
        el.setAttribute("data-type-check", String(n++));
      }
    }
    return n;
  });
  const out: TextFinding[] = [];
  if (count) {
    const { root } = await cdp.send("DOM.getDocument", { depth: -1 });
    const { nodeIds } = await cdp.send("DOM.querySelectorAll", { nodeId: root.nodeId, selector: "[data-type-check]" });
    for (const nodeId of nodeIds) {
      const { fonts } = await cdp.send("CSS.getPlatformFontsForNode", { nodeId });
      const system = fonts.filter((f) => !f.isCustomFont);
      if (system.length) {
        const { outerHTML } = await cdp.send("DOM.getOuterHTML", { nodeId });
        out.push({ kind: "system-font", where: outerHTML.slice(0, 120), detail: `system font: ${system.map((f) => `${f.familyName} (${f.glyphCount} glyphs)`).join(", ")}` });
      }
    }
  }
  await page.evaluate(() => document.querySelectorAll("[data-type-check]").forEach((el) => el.removeAttribute("data-type-check")));
  return out;
}

/** Measures the screen that is open now, at every width. */
async function check(screen: string, locale: AppLocale) {
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  const t = M[locale];
  assert.equal(await page.title(), t.appName, `${screen} ${locale}: <title>`);
  assert.equal(await page.getAttribute("html", "lang"), locale);
  assert.equal(await page.getAttribute("html", "dir"), locale === "ar" ? "rtl" : "ltr");
  const loaded = await page.evaluate(() => [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family.replace(/["']/g, "")));
  const own = locale === "ar" ? "IBM Plex Sans Arabic" : "Space Grotesk";
  assert.ok(loaded.includes(own), `${screen} ${locale}: ${own} loaded (${loaded.join(", ")})`);

  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    const found = [...(await page.evaluate(measureText, MAX_CHARS)), ...(width === WIDTHS[0] ? await systemFonts() : [])];
    for (const f of found) findings.push({ ...f, screen, locale, width });
    checked.push(`${screen} ${locale} ${width}px: ${found.length ? `${found.length} finding(s)` : "ok"}`);
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

async function open(path: string, heading: string) {
  await page.goto(`${WEB}${path}`);
  await page.getByRole("heading", { level: 1, name: heading }).waitFor();
}

test("signed-out screens, both languages", async () => {
  for (const locale of ["ar", "en"] as const) {
    const t = M[locale];
    await open(`/${locale}/sign-in`, t.auth.signInTitle);
    await check("sign-in", locale);
    await open(`/${locale}/sign-up`, t.auth.signUpTitle);
    await check("sign-up", locale);
    await page.click("button[type=submit]");
    await page.locator("#email-error").getByText(t.auth.badEmail).waitFor();
    await check("sign-up with errors", locale);
    await open(`/${locale}/forgot-password`, t.auth.forgotTitle);
    await check("forgot-password", locale);
    await open(`/${locale}/reset-password`, t.auth.resetTitle);
    await check("reset-password", locale);
  }
});

test("signed-in screens, both languages", async () => {
  await open("/ar/sign-up", ar.auth.signUpTitle);
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();
  for (const locale of ["ar", "en"] as const) {
    await open(`/${locale}/wardrobe`, M[locale].wardrobe.title);
    await page.getByText(M[locale].wardrobe.empty).waitFor();
    await check("wardrobe, empty", locale);
  }

  await open("/ar/wardrobe/new", ar.item.addTitle);
  await page.fill("#name", ITEM_NAME);
  await page.fill("#category", "جلابية");
  await page.fill("#primaryColor", "أبيض");
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);
  itemPath = (await page.locator("a.item-link").first().getAttribute("href"))!.replace(/^\/ar/, "");

  for (const locale of ["ar", "en"] as const) {
    const t = M[locale];
    await open(`/${locale}/wardrobe`, t.wardrobe.title);
    await page.locator("a.item-link").first().waitFor();
    await check("wardrobe", locale);
    await open(`/${locale}/wardrobe/new`, t.item.addTitle);
    await check("add item", locale);
    await page.click("button[type=submit]");
    await page.locator("#name-error").getByText(t.common.required).waitFor();
    await check("add item with errors", locale);
    await open(`/${locale}${itemPath}`, ITEM_NAME);
    await check("item", locale);
    await page.getByRole("button", { name: t.itemPage.deleteItem }).click();
    await page.getByRole("dialog", { name: t.itemPage.deleteTitle }).waitFor();
    await check("item, delete dialog", locale);
    await page.keyboard.press("Escape");
    await open(`/${locale}/dashboard`, t.dashboard.title);
    await check("dashboard", locale);
    await open(`/${locale}/profile`, t.profile.title);
    await check("profile", locale);
    await page.getByRole("button", { name: t.profile.deleteAccount }).click();
    await page.getByRole("dialog", { name: t.profile.deleteAccountTitle }).waitFor();
    await check("profile, delete account dialog", locale);
    await page.keyboard.press("Escape");
  }
});

test("no text problems on any screen", () => {
  writeFileSync(`${SHOTS}/typography.json`, JSON.stringify({ checked, findings }, null, 2));
  console.log(checked.join("\n"));
  for (const f of findings) console.log(`FINDING ${f.kind} | ${f.screen} | ${f.locale} | ${f.width}px | ${f.where} | ${f.detail}`);
  assert.ok(checked.length > 0, "nothing was checked");
  assert.equal(findings.length, 0, `${findings.length} text problem(s); see the lines above`);
});
