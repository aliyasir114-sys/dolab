/**
 * The app icon (apps/web/app/icon.svg; notice #116), approved by Ali and Gemini on 2026-12-07:
 * served as is, named by every page's <link rel="icon">, and pictured for review at tab size.
 */
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { chromium, type Browser } from "playwright";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const ICON = readFileSync(new URL("../app/icon.svg", import.meta.url), "utf8");

let browser: Browser;

before(async () => {
  mkdirSync(SHOTS, { recursive: true });
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
});

test("the site serves the approved icon as it is", async () => {
  const response = await fetch(new URL("/icon.svg", WEB));
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^image\/svg\+xml/);
  assert.equal(await response.text(), ICON);
  // Only the palette of the design system.
  assert.deepEqual([...new Set(ICON.match(/#[0-9A-Fa-f]{6}/g))].sort(), ["#080808", "#F5F5F5"]);
});

test("every page names it as its icon, in both languages", async () => {
  const page = await browser.newPage();
  for (const path of ["/ar/sign-in", "/en/sign-in", "/ar/register"]) {
    await page.goto(new URL(path, WEB).href);
    const icons = await page.locator('link[rel="icon"]').evaluateAll((links) =>
      links.map((l) => ({ href: (l as HTMLLinkElement).href, type: l.getAttribute("type") })));
    assert.ok(icons.some((i) => new URL(i.href).pathname === "/icon.svg" && i.type === "image/svg+xml"),
      `${path}: ${JSON.stringify(icons)}`);
  }
  await page.close();
});

test("a picture of the icon at tab size, for the review", async () => {
  const page = await browser.newPage({ viewport: { width: 760, height: 300 }, deviceScaleFactor: 2 });
  await page.goto(new URL("/en/sign-in", WEB).href);
  const title = await page.title();
  const src = new URL("/icon.svg", WEB).href;
  // A browser's tab strip is not part of a page, so this draws one around the icon the site
  // serves: how it reads at 16 px in a tab, then larger.
  await page.setContent(`<!doctype html><html><body style="margin:0;background:#dee1e6;font:13px system-ui">
    <div style="display:flex;gap:2px;padding:8px 8px 0">
      <div style="display:flex;align-items:center;gap:8px;width:220px;padding:8px 12px;background:#fff;border-radius:8px 8px 0 0">
        <img src="${src}" width="16" height="16" alt=""><span>${title}</span></div>
      <div style="display:flex;align-items:center;gap:8px;width:180px;padding:8px 12px;color:#555">
        <span style="width:16px;height:16px;background:#bbb;border-radius:50%"></span><span>Another tab</span></div>
    </div>
    <div style="background:#fff;height:240px;display:flex;align-items:center;gap:32px;padding:0 24px">
      ${[16, 32, 48, 96, 180].map((s) => `<figure style="margin:0;text-align:center"><img src="${src}" width="${s}" height="${s}" alt="DOLAB">
        <figcaption style="color:#5e5e5e">${s} px</figcaption></figure>`).join("")}
    </div></body></html>`);
  await page.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth > 0));
  const shot = await page.screenshot();
  writeFileSync(`${SHOTS}/app-icon.png`, shot);
  // For a reviewer without access to the artifact (notice #116): the picture, in the log, in
  // lines short enough not to be cut.
  const b64 = shot.toString("base64");
  for (let i = 0; i * 20_000 < b64.length; i++) console.log(`APP_ICON_PNG_B64 ${i} ${b64.slice(i * 20_000, (i + 1) * 20_000)}`);
  await page.close();
});
