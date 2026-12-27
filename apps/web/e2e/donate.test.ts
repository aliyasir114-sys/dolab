// Donations (PRD 4.8): choose items, say who they go to, confirm; the items become donated, leave
// the stylist, show under their own filter, and the history says how they were handed over (D7).
// Runs against the real API, with its own account.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { chromium, type Browser, type Page } from "playwright";
import { ar, en } from "../lib/i18n/messages.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-donate-${Date.now()}@example.com`;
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

async function addItem(name: string, category: string) {
  await page.goto(`${WEB}/ar/wardrobe/new`);
  await page.getByRole("heading", { level: 1, name: ar.item.addTitle }).waitFor();
  await page.fill("#name", name);
  await page.fill("#category", category);
  await page.click("button[type=submit]");
  await page.waitForURL(/\/ar\/wardrobe$/);
}

test("donate from an item's page and from the wardrobe (Arabic, then English)", async () => {
  await page.goto(`${WEB}/ar/sign-up`);
  await page.getByRole("heading", { level: 1, name: ar.auth.signUpTitle }).waitFor();
  await page.fill("#email", EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();

  await addItem("قميص قديم", "قميص");
  await addItem("بنطلون واسع", "بنطلون");
  await addItem("حذاء رياضي", "حذاء");

  // No donation yet, so no "donated" filter.
  const filters = page.getByRole("group", { name: ar.wardrobe.statusGroup });
  await filters.getByRole("button", { name: ar.wardrobe.all }).waitFor();
  assert.equal(await filters.getByRole("button", { name: ar.status.donated }).count(), 0);

  // From the item's page the item starts chosen.
  await page.getByRole("link", { name: "قميص قديم" }).click();
  await page.getByRole("heading", { level: 1, name: "قميص قديم" }).waitFor();
  await page.getByRole("link", { name: ar.donate.fromItem }).click();
  await page.getByRole("heading", { level: 1, name: ar.donate.title }).waitFor();
  const shirt = page.getByRole("checkbox", { name: /قميص قديم/ });
  await shirt.waitFor();
  assert.equal(await shirt.isChecked(), true);
  assert.equal(await page.getByRole("checkbox", { name: /بنطلون واسع/ }).isChecked(), false);
  await page.getByRole("checkbox", { name: /بنطلون واسع/ }).check();
  await page.getByText("اخترت: قطعتان.").waitFor();

  await page.getByRole("radio", { name: ar.donate.person }).check({ force: true });
  await page.getByLabel(ar.donate.personName).fill("سارة");
  await page.screenshot({ path: `${SHOTS}/donate-ar.png`, fullPage: true });

  // Asks first, and Cancel keeps everything as it was.
  await page.getByRole("button", { name: ar.donate.submit }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByText(ar.donate.confirmBody).waitFor();
  await dialog.getByRole("button", { name: ar.common.cancel }).click();
  await dialog.waitFor({ state: "detached" });
  assert.equal(await shirt.isChecked(), true);

  await page.getByRole("button", { name: ar.donate.submit }).click();
  await page.getByRole("dialog").getByRole("button", { name: ar.donate.confirm }).click();
  await page.getByRole("status").getByText("تم التبرع: قطعتان. شكراً لك.").waitFor();

  // Gone from the list, and in the history as handed to a person, with the record's caveat.
  await page.getByRole("checkbox", { name: /قميص قديم/ }).waitFor({ state: "detached" });
  await page.getByRole("checkbox", { name: /حذاء رياضي/ }).waitFor();
  const history = page.getByRole("region", { name: ar.donate.historyTitle });
  await history.getByText(ar.donate.toPerson).waitFor();
  await history.getByText("سارة").waitFor();
  await history.getByText(ar.donate.unconfirmed).waitFor();
  await history.getByRole("link", { name: "قميص قديم" }).waitFor();

  // The wardrobe now has a "donated" filter with the two items.
  await page.goto(`${WEB}/ar/wardrobe`);
  await filters.getByRole("button", { name: new RegExp(ar.status.donated) }).click();
  // The filter is on once the item not donated has gone from the grid.
  await page.getByRole("heading", { level: 2, name: "حذاء رياضي" }).waitFor({ state: "detached" });
  await page.getByRole("heading", { level: 2, name: "قميص قديم" }).waitFor();
  assert.equal(await page.locator(".item-card").count(), 2);

  // A donated item's page offers no donation, and links to the history.
  await page.getByRole("link", { name: "قميص قديم" }).click();
  await page.getByRole("heading", { level: 1, name: "قميص قديم" }).waitFor();
  assert.equal(await page.getByRole("link", { name: ar.donate.fromItem }).count(), 0);
  await page.getByRole("link", { name: ar.donate.historyTitle }).waitFor();

  // English: the last item, to a charity, from the wardrobe's own link.
  await page.goto(`${WEB}/en/wardrobe`);
  await page.getByRole("link", { name: en.donate.fromWardrobe }).click();
  await page.getByRole("heading", { level: 1, name: en.donate.title }).waitFor();
  await page.getByRole("button", { name: en.donate.submit }).click();
  await page.getByRole("alert").getByText(en.donate.pickOne).waitFor();
  await page.getByRole("checkbox", { name: /حذاء رياضي/ }).check();
  await page.getByLabel(en.donate.charityName).fill("Red Crescent");
  await page.getByRole("button", { name: en.donate.submit }).click();
  await page.getByRole("dialog").getByRole("button", { name: en.donate.confirm }).click();
  await page.getByRole("status").getByText("Donated: 1 item. Thank you.").waitFor();
  await page.getByText(en.donate.none).waitFor();
  await page.getByRole("region", { name: en.donate.historyTitle }).getByText(en.donate.toCharity).waitFor();
  await page.screenshot({ path: `${SHOTS}/donate-en.png`, fullPage: true });

  // Within 24 hours a donation can be undone: the newest one, the shoes, come back.
  const newest = page.getByRole("region", { name: en.donate.historyTitle }).getByRole("listitem").first();
  await newest.getByText(en.donate.toCharity).waitFor();
  await newest.getByRole("button", { name: en.donate.undo }).click();
  await page.getByRole("dialog").getByText(en.donate.undoBody).waitFor();
  await page.getByRole("dialog").getByRole("button", { name: en.donate.undoConfirm }).click();
  await page.getByRole("status").getByText(en.donate.undone).waitFor();
  await page.getByRole("checkbox", { name: /حذاء رياضي/ }).waitFor();
  assert.equal(await page.getByRole("region", { name: en.donate.historyTitle }).getByRole("listitem").count(), 1);

  assert.deepEqual(problems, []);
});
