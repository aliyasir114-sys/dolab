/**
 * The error pages (notice #121): 404 in the visitor's language under /ar and /en, in both
 * languages for an address with no language, and 500 with no technical details. The 500 page
 * is reached through app/[locale]/e2e-error, which fails only when the test server sets
 * DOLAB_E2E_ERROR_PAGE=1 (.github/workflows/web.yml).
 */
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, readFileSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";

let browser: Browser;

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
});

async function open(path: string): Promise<{ page: Page; status: number | undefined }> {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const response = await page.goto(new URL(path, WEB).href);
  return { page, status: response?.status() };
}

async function hrefs(page: Page, selector: string): Promise<string[]> {
  return page.locator(selector).evaluateAll((links) => links.map((l) => new URL((l as HTMLAnchorElement).href).pathname));
}

/** Words that would mean an error detail reached the visitor. */
const TECHNICAL = /deliberate|e2e:|digest|stack|Error:|TypeError|at \w+ \(|node_modules|\.tsx?\b/i;

async function shot(page: Page, name: string) {
  await page.mouse.move(0, 0);
  const path = `${SHOTS}/${name}.png`;
  await page.screenshot({ path });
  // The artifact host is out of reach for review tools; the log is not.
  const b64 = readFileSync(path).toString("base64");
  for (let i = 0; i * 20_000 < b64.length; i++) console.log(`ERROR_PAGE_PNG_B64 ${name} ${i} ${b64.slice(i * 20_000, (i + 1) * 20_000)}`);
}

for (const [locale, t] of [["ar", ar], ["en", en]] as const) {
  test(`404 under /${locale} is in that language, with the site header`, async () => {
    const { page, status } = await open(`/${locale}/no-such-page`);
    assert.equal(status, 404);
    assert.equal(await page.getAttribute("html", "lang"), locale);
    assert.equal(await page.getAttribute("html", "dir"), locale === "ar" ? "rtl" : "ltr");
    await page.getByRole("heading", { level: 1, name: t.errors.notFoundTitle }).waitFor();
    assert.ok((await page.locator("main").innerText()).includes(t.errors.notFoundBody));
    assert.deepEqual(await hrefs(page, "main a"), [`/${locale}/wardrobe`]);
    // The language switch keeps the address, so it lands on the other language's 404.
    const other = locale === "ar" ? "en" : "ar";
    assert.deepEqual(await hrefs(page, "header a.lang-switch"), [`/${other}/no-such-page`]);
    // The code sits at the start of the line, like the title: right in Arabic, left in English.
    const [code, title] = await Promise.all([".status-code", "h1"].map((s) => page.locator(s).boundingBox()));
    const start = (b: typeof code) => (locale === "ar" ? b!.x + b!.width : b!.x);
    assert.ok(Math.abs(start(code) - start(title)) < 2, `code at ${start(code)}, title at ${start(title)}`);
    assert.equal(await page.getAttribute('meta[name="robots"]', "content").then((c) => /noindex/.test(c ?? "")), true);
    await shot(page, `404-${locale}`);
    await page.close();
  });
}

test("a deeper address under a language is the same 404", async () => {
  const { page, status } = await open("/en/wardrobe/x/y/z");
  assert.equal(status, 404);
  await page.getByRole("heading", { level: 1, name: en.errors.notFoundTitle }).waitFor();
  await page.close();
});

test("404 for an address with no language is in both languages", async () => {
  const { page, status } = await open("/no-such-page");
  assert.equal(status, 404);
  assert.equal(await page.getAttribute("html", "lang"), "ar");
  await page.getByRole("heading", { level: 1, name: ar.errors.notFoundTitle }).waitFor();
  const english = page.locator('section[lang="en"]');
  assert.equal(await english.getAttribute("dir"), "ltr");
  assert.equal(await english.getByRole("heading", { level: 2 }).innerText(), en.errors.notFoundTitle);
  assert.deepEqual(await hrefs(page, "main a"), ["/ar/wardrobe", "/en/wardrobe"]);
  assert.equal(await page.locator('link[rel="stylesheet"]').count() > 0, true, "the design system is loaded");
  await shot(page, "404-bilingual");
  await page.close();
});

for (const [locale, t] of [["ar", ar], ["en", en]] as const) {
  test(`500 under /${locale} is in that language, with no technical details`, async () => {
    const { page, status } = await open(`/${locale}/e2e-error`);
    console.log(`500 page /${locale}/e2e-error: HTTP ${status}`);
    await page.getByRole("heading", { level: 1, name: t.errors.serverTitle }).waitFor();
    assert.equal(await page.getAttribute("html", "lang"), locale);
    const text = await page.locator("body").innerText();
    assert.ok(text.includes(t.errors.serverBody));
    assert.doesNotMatch(text, TECHNICAL);
    assert.deepEqual(await hrefs(page, "main a"), [`/${locale}/wardrobe`]);
    await shot(page, `500-${locale}`);
    // Trying again renders the page again; it still fails, so the same page comes back.
    await page.getByRole("button", { name: t.errors.retry }).click();
    await page.getByRole("heading", { level: 1, name: t.errors.serverTitle }).waitFor();
    assert.doesNotMatch(await page.locator("body").innerText(), TECHNICAL);
    await page.close();
  });
}
