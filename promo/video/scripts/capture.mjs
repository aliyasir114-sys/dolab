// Screenshots of the live demo site, per locale, for the app scenes (Task 3).
// Re-seeds first so every run starts from the same wardrobe.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { ACCOUNTS, SHOTS_DIR, WEB, isMain, launchChromium, readManifest } from "./lib.mjs";
import { seed } from "./seed.mjs";

const LABELS = {
  ar: { laundry: "في الغسيل", stored: "مخزّن", wearToday: "ارتديتها اليوم", wearCount: "مرات الارتداء" },
  en: { laundry: "In the laundry", stored: "Stored", wearToday: "I wore it today", wearCount: "Times worn" },
};

async function settle(page) {
  await page.waitForLoadState("networkidle");
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => { i.onload = i.onerror = r; }))));
  });
  await page.waitForTimeout(300);
}

export async function capture(lang) {
  await seed(lang);
  const m = await readManifest();
  const snapItem = m.find((e) => e.role === "snap"), storyItem = m.find((e) => e.role === "story");
  const dir = path.join(SHOTS_DIR, lang);
  await mkdir(dir, { recursive: true });
  const browser = await launchChromium();
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, locale: lang });
  const shot = async (name, opts = {}) => { await settle(page); await page.screenshot({ path: path.join(dir, `${name}.png`), ...opts }); };
  const L = LABELS[lang];
  // Where the scenes draw their tap rings: centre of each control, in 390-wide CSS px of the screenshot.
  const taps = {};
  const tap = async (key, loc) => { const b = await loc.boundingBox(); taps[key] = { x: b.x + b.width / 2, y: b.y + b.height / 2 }; };

  await page.goto(`${WEB}/${lang}/sign-in`);
  await page.fill("#email", ACCOUNTS[lang].email);
  await page.fill("#password", ACCOUNTS[lang].password);
  await page.click("button[type=submit]");
  await page.waitForURL(new RegExp(`/${lang}/wardrobe`));
  await shot("wardrobe-all");
  await tap("laundry", page.getByRole("button", { name: L.laundry }));
  await tap("stored", page.getByRole("button", { name: L.stored }));
  await page.getByRole("button", { name: L.laundry }).click();
  await shot("wardrobe-laundry");
  await page.getByRole("button", { name: L.stored }).click();
  await shot("wardrobe-stored");

  await page.goto(`${WEB}/${lang}/wardrobe/new`);
  await shot("new-empty");
  await page.fill("#name", snapItem[`name_${lang}`]);
  await page.fill("#category", snapItem[`category_${lang}`]);
  await page.fill("#primaryColor", snapItem[`color_${lang}`]);
  await shot("new-filled");
  // Uploaded under a plain name: the pilot shows "01-shirt.jpg" reordered in RTL ("shirt.jpg-01").
  const buffer = await readFile(path.join(path.dirname(SHOTS_DIR), "assets", "photos", snapItem.file));
  await page.setInputFiles("#photos", { name: "dress.jpg", mimeType: "image/jpeg", buffer });
  await page.locator("#photos-summary").evaluate((el) => el.scrollIntoView({ block: "center" }));
  await tap("photos", page.locator("label.file-button"));
  await shot("new-photo");

  await page.goto(`${WEB}/${lang}/wardrobe`);
  await page.locator(".item-card").filter({ hasText: storyItem[`name_${lang}`] }).first().click();
  await page.getByRole("button", { name: L.wearToday }).waitFor();
  const centre = () => page.getByRole("button", { name: L.wearToday }).evaluate((el) => el.scrollIntoView({ block: "center" }));
  await centre();
  await shot("item");
  await tap("wear", page.getByRole("button", { name: L.wearToday }));
  // The wear count's number: the element right after its label.
  taps.wearCount = await page.getByText(L.wearCount, { exact: true }).first().locator("xpath=following-sibling::*[1]").evaluate((el) => {
    const range = document.createRange(); range.selectNodeContents(el);
    const r = range.getBoundingClientRect(); // the digits, not the full-width row
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });
  await page.getByRole("button", { name: L.wearToday }).click();
  await page.waitForTimeout(800);
  await centre();
  await shot("item-worn");

  await page.goto(`${WEB}/${lang}/dashboard`);
  await shot("dashboard", { fullPage: true });
  taps.dashboardHeight = await page.evaluate(() => document.documentElement.scrollHeight);
  await writeFile(path.join(dir, "taps.json"), JSON.stringify(taps, null, 2));
  await browser.close();
}

if (isMain(import.meta.url)) {
  for (const lang of (process.argv[2] ?? "ar").split(",")) { await capture(lang); console.log(`${lang}: captured`); }
}
