// Phase 2, W3 and W4: the add-item form reads the first photo and suggests the item's colours
// (docs/proposals/phase-2-smart-wardrobe.md). Runs against the real API.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-colours-${Date.now()}@example.com`;
const PASSWORD = "a-long-test-password";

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

/** A garment-like shape in the middle of a plain background, drawn in the page, as a JPEG. */
async function photo(fill: string, background: string, size = 800): Promise<Buffer> {
  const dataUrl = await page.evaluate(([f, b, s]) => {
    const canvas = document.createElement("canvas");
    canvas.width = s;
    canvas.height = s;
    const g = canvas.getContext("2d")!;
    g.fillStyle = b;
    g.fillRect(0, 0, s, s);
    g.fillStyle = f;
    g.beginPath();
    for (const [x, y] of [[.3, .15], [.7, .15], [.9, .35], [.75, .42], [.72, .85], [.28, .85], [.25, .42], [.1, .35]]) {
      g.lineTo(x * s, y * s);
    }
    g.fill();
    return canvas.toDataURL("image/jpeg", 0.9);
  }, [fill, background, size] as const);
  return Buffer.from(dataUrl.split(",")[1], "base64");
}

async function openForm(locale: "ar" | "en") {
  await page.goto(`${WEB}/${locale}/wardrobe/new`);
  await page.getByRole("heading", { level: 1, name: (locale === "ar" ? ar : en).item.addTitle }).waitFor();
}

test("a photo fills the colour, the user can pick another, and the item keeps it (Arabic)", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);

  await openForm("ar");
  await page.fill("#name", "قميص كحلي");
  // The type from the quick-pick list (decision D2-Q1): one press fills the field.
  const shirt = page.getByRole("group", { name: ar.item.typeQuickPick }).getByRole("button", { name: "قميص", exact: true });
  await shirt.click();
  assert.equal(await page.inputValue("#category"), "قميص");
  assert.equal(await shirt.getAttribute("aria-pressed"), "true");
  await page.setInputFiles("#photos", { name: "navy.jpg", mimeType: "image/jpeg", buffer: await photo("#1c264b", "#d7c3a0") });

  const panel = page.getByRole("region", { name: ar.item.suggestedColours });
  await panel.waitFor();
  assert.equal(await page.inputValue("#primaryColor"), "كحلي");
  const navy = panel.getByRole("button", { name: ar.item.useColour.replace("{colour}", "كحلي") });
  assert.equal(await navy.getAttribute("aria-pressed"), "true");
  await page.mouse.move(0, 0);
  await page.screenshot({ path: `${SHOTS}/colours-suggested-ar.png`, fullPage: true });

  // A colour the user typed is never replaced by a newer reading.
  await page.fill("#primaryColor", "أزرق غامق");
  await page.setInputFiles("#photos", { name: "again.jpg", mimeType: "image/jpeg", buffer: await photo("#1c264b", "#d7c3a0") });
  await panel.waitFor();
  await page.getByText(ar.item.photoReading).waitFor({ state: "hidden" });
  assert.equal(await page.inputValue("#primaryColor"), "أزرق غامق");

  // Pressing the suggestion puts it back, and the item is saved with it.
  await navy.click();
  assert.equal(await page.inputValue("#primaryColor"), "كحلي");
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);
  await page.locator(".item-link").filter({ hasText: "قميص كحلي" }).click();
  await page.getByRole("heading", { level: 1, name: "قميص كحلي" }).waitFor();
  await page.getByText("كحلي", { exact: true }).first().waitFor();
});

test("a dark photo gets a warning and fills nothing when unsure (English)", async () => {
  await openForm("en");
  const dark = await photo("#2a0a0a", "#0a0a0a");
  await page.setInputFiles("#photos", { name: "dark.jpg", mimeType: "image/jpeg", buffer: dark });
  const panel = page.getByRole("region", { name: en.item.suggestedColours });
  await panel.waitFor();
  await panel.getByText(en.item.quality.too_dark).waitFor();
  await panel.getByText(en.item.unsureHint).waitFor();
  assert.equal(await page.inputValue("#primaryColor"), "");
  await page.mouse.move(0, 0);
  await page.screenshot({ path: `${SHOTS}/colours-warnings-en.png`, fullPage: true });
});

test("no unexpected console errors or script errors", () => {
  assert.deepEqual(problems, []);
});
