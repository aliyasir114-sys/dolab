/**
 * Type and layout of every screen with the real WOFF2 fonts, in Chromium, in Arabic and English,
 * at 320 px (WCAG 1.4.10 reflow), 640 px (the layout of 1280 px at 200% zoom; not real browser
 * zoom) and 1280 px. Its own account, so it does not depend on the other e2e files.
 *
 * For each screen: the page's font files are loaded; no text is drawn with a system font (Chromium
 * reports the font that drew each element, CDP CSS.getPlatformFontsForNode); <title> and
 * <html lang dir> are in the page's language; and e2e/text-layout.ts finds nothing (no sideways
 * scrolling, no text outside the screen or its box, nothing clipped, controls on one line,
 * running text at most 80 characters per line). Text inside form fields (values, placeholders, the
 * parts of a date, the option a select shows) is drawn in the field's built-in shadow tree, which
 * the page cannot reach: fieldText() measures it through CDP, and text-layout.ts measureOptions()
 * every option of each select. Every finding is written to typography.json in the screenshots
 * folder and printed, then the test fails if there is any.
 *
 * A value the user typed that is longer than its field scrolls inside it, as in every browser:
 * that is recorded as a note (with a check that the value's first character is visible), not as
 * a finding. So are the long time zone names on the narrowest phones (KNOWN below).
 */
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium, type Browser, type BrowserContext, type CDPSession, type Page } from "playwright";
import { ar, en, type AppLocale } from "../lib/i18n/messages.ts";
import { measureOptions, measureText, removeOptionProbes, type TextFinding } from "./text-layout.ts";

const WEB = process.env.WEB_URL ?? "http://localhost:3000";
const SHOTS = process.env.SHOTS_DIR ?? "e2e/shots";
const EMAIL = `e2e-type-${Date.now()}@example.com`;
const ADMIN_EMAIL = "e2e-type-admin@example.com";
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
const notes: Finding[] = [];
const checked: string[] = [];
const reviewed: string[] = [];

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
      if (el.closest("script, style, select")) continue; // fields are checked by fieldText()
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

/**
 * Known and accepted (Ali, 2026-11-29): on a phone narrower than 400px the longest time zone names
 * (such as America/North_Dakota/New_Salem) are wider than the field once chosen; the open list
 * shows them in full. Recorded as notes. From 400px up they must fit.
 *
 */
// The same rule for both measurements of a time zone: each option drawn in the select's font
// (measureOptions, "select#timezone option …") and the option the field shows (fieldText,
// "select#timezone shown option …"). Only a cut at the side: a font, height or visibility problem
// in this field still fails.
// The country list (phase 4e) is the same kind of list: a few long names of places, such as
// "South Georgia & South Sandwich Islands", are wider than the field on a phone narrower than
// 400px; the open list shows them in full. From 400px up they must fit.
const KNOWN = (f: TextFinding, width: number) =>
  f.kind === "clipped" && f.axis === "x" && width < 400 &&
  /^select#(timezone|country|account-country) (option|shown option) /.test(f.where);

type CdpNode = { nodeId: number; nodeType: number; nodeName: string; nodeValue?: string; attributes?: string[]; children?: CdpNode[]; shadowRoots?: CdpNode[] };
const FIELD_TYPES_SKIPPED = new Set(["hidden", "file", "checkbox", "radio", "submit", "button", "reset", "image"]);
const FREE_TEXT = new Set(["text", "search", "email", "password", "tel", "url", "textarea"]);

/**
 * Text drawn inside the visible form fields: which font drew it, and whether it fits the field's
 * content box (inside its padding and border, so a select's chevron room counts as outside).
 * Throws, naming each field, when a visible field shows text that could not be measured.
 */
async function fieldText(withFonts: boolean): Promise<{ found: TextFinding[]; noted: TextFinding[]; measured: Array<{ field: string; part: string; text: string }> }> {
  const all: Array<{ field: string; part: string; text: string }> = [];
  const found: TextFinding[] = [];
  const noted: TextFinding[] = [];
  const unmeasured: string[] = [];
  const frames = () => page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  const attr = (n: CdpNode, name: string) => {
    const a = n.attributes ?? [];
    const i = a.indexOf(name);
    return i >= 0 && i % 2 === 0 ? a[i + 1] : undefined;
  };
  const isField = (n: CdpNode) => (n.nodeName === "INPUT" && !FIELD_TYPES_SKIPPED.has(attr(n, "type") ?? "text")) || n.nodeName === "TEXTAREA" || n.nodeName === "SELECT";
  // Chromium builds a field's shadow tree (where its text is drawn) at layout, so a field shown a
  // moment ago may not have one yet: read again after a layout, a few times, before going on.
  let fields: CdpNode[] = [];
  for (let attempt = 0; ; attempt++) {
    await page.evaluate(() => document.body.getBoundingClientRect());
    await frames();
    const { root } = await cdp.send("DOM.getDocument", { depth: -1, pierce: true }) as { root: CdpNode };
    fields = [];
    const walk = (n: CdpNode) => {
      if (isField(n)) fields.push(n);
      for (const c of [...(n.children ?? []), ...(n.shadowRoots ?? [])]) walk(c);
    };
    walk(root);
    if (fields.every((f) => f.shadowRoots?.length) || attempt === 4) break;
  }
  // The text nodes in a field's shadow tree, with the shadow part that holds each one.
  const shadowTexts = (n: CdpNode, part = "value", out: Array<{ node: CdpNode; part: string }> = []) => {
    const pseudo = attr(n, "pseudo");
    const here = pseudo === "-webkit-input-placeholder" ? "placeholder" : pseudo?.includes("datetime") ? "date" : part;
    if (n.nodeType === 3 && n.nodeValue?.trim()) out.push({ node: n, part: here });
    for (const c of n.children ?? []) shadowTexts(c, here, out);
    return out;
  };
  for (const field of fields) {
    const { object } = await cdp.send("DOM.resolveNode", { nodeId: field.nodeId });
    const info = (await cdp.send("Runtime.callFunctionOn", {
      objectId: object.objectId!,
      returnByValue: true,
      functionDeclaration: `function () {
        const s = getComputedStyle(this), r = this.getBoundingClientRect();
        const shown = s.display !== "none" && s.visibility === "visible" && r.width >= 1 && r.height >= 1 && !this.closest(".visually-hidden, [hidden]");
        const kind = this.tagName === "INPUT" ? this.type : this.tagName.toLowerCase();
        // What the field shows: the date parts, the chosen option, the value, or else the placeholder.
        let expected = null;
        if (["date", "time", "month", "week", "datetime-local"].includes(kind)) expected = { parts: true };
        else if (kind === "select") expected = this.selectedOptions[0] ? { text: this.selectedOptions[0].label } : null;
        else if (this.value) expected = { text: this.value };
        else if (this.placeholder) expected = { text: this.placeholder };
        return { shown, id: this.id, kind, expected };
      }`,
    })).result.value as { shown: boolean; id: string; kind: string; expected: null | { parts: true } | { text: string } };
    if (!info.shown) continue;
    const label = `${info.kind}#${info.id}`;
    const measured: Array<{ part: string; text: string }> = [];
    if (withFonts) {
      const { fonts } = await cdp.send("CSS.getPlatformFontsForNode", { nodeId: field.nodeId });
      const system = fonts.filter((f) => !f.isCustomFont);
      if (system.length) found.push({ kind: "system-font", where: label, detail: `system font: ${system.map((f) => `${f.familyName} (${f.glyphCount} glyphs)`).join(", ")}` });
    }
    // All text in a select's shadow tree is the option it shows.
    const start = info.kind === "select" ? "shown option" : "value";
    for (const { node, part } of (field.shadowRoots ?? []).flatMap((sr) => shadowTexts(sr, start))) {
      const { object: text } = await cdp.send("DOM.resolveNode", { nodeId: node.nodeId });
      const g = (await cdp.send("Runtime.callFunctionOn", {
        objectId: text.objectId!,
        returnByValue: true,
        functionDeclaration: `function () {
          const holder = this.parentElement, host = this.getRootNode().host;
          // Not shown (the placeholder while there is a value): nothing to measure.
          if (holder && !holder.checkVisibility({ visibilityProperty: true, opacityProperty: false })) return { hidden: true };
          const s = getComputedStyle(host), h = host.getBoundingClientRect();
          const left = h.left + parseFloat(s.borderLeftWidth) + parseFloat(s.paddingLeft);
          const right = h.right - parseFloat(s.borderRightWidth) - parseFloat(s.paddingRight);
          const range = document.createRange();
          range.selectNodeContents(this);
          const b = range.getBoundingClientRect();
          // Shown, but nothing drawn that can be measured: the caller fails, naming it.
          if (b.width < 1 || b.height < 1) return { unmeasurable: true };
          range.setStart(this, 0);
          range.setEnd(this, 1);
          const first = range.getBoundingClientRect();
          return { text: this.data, left, right, top: h.top, bottom: h.bottom, b: { left: b.left, right: b.right, top: b.top, bottom: b.bottom },
                   firstInside: first.left >= left - 0.5 && first.right <= right + 0.5 };
        }`,
      })).result.value as { hidden: true } | { unmeasurable: true } | { text: string; left: number; right: number; top: number; bottom: number; b: { left: number; right: number; top: number; bottom: number }; firstInside: boolean };
      if ("hidden" in g) continue;
      if ("unmeasurable" in g) {
        // Every shown part counts: one date part (or any other shown text) that cannot be
        // measured fails the field, even when the others were measured.
        unmeasured.push(`${label}: ${part} "${node.nodeValue}" is shown but could not be measured`);
        continue;
      }
      measured.push({ part, text: g.text });
      all.push({ field: label, part, text: g.text });
      const where = `${label} ${part} "${g.text.length > 40 ? `${g.text.slice(0, 40)}…` : g.text}"`;
      const sideways = g.b.left < g.left - 0.5 || g.b.right > g.right + 0.5;
      const detail = `text ${Math.round(g.b.left)}..${Math.round(g.b.right)}, room ${Math.round(g.left)}..${Math.round(g.right)}`;
      if (g.b.top < g.top - 0.5 || g.b.bottom > g.bottom + 0.5) {
        found.push({ kind: "clipped", axis: "y", where, detail: `text ${Math.round(g.b.top)}..${Math.round(g.b.bottom)} taller than the field ${Math.round(g.top)}..${Math.round(g.bottom)}` });
      }
      if (!sideways) continue;
      if (part === "value" && FREE_TEXT.has(info.kind) && g.firstInside) noted.push({ kind: "clipped", axis: "x", where, detail: `${detail}; longer than the field, scrolls inside it, starts in view` });
      else found.push({ kind: "clipped", axis: "x", where, detail });
    }
    // Every visible field that shows text must have had that text measured: a shadow tree alone,
    // or a text node that is not drawn, is not a measurement.
    const same = (a: string, b: string) => a.replace(/\s+/g, " ").trim() === b.replace(/\s+/g, " ").trim();
    const expected = info.expected;
    if (expected && "parts" in expected) {
      if (!measured.some((m) => m.part === "date")) unmeasured.push(`${label}: no date part measured${field.shadowRoots?.length ? "" : " (no shadow tree)"}`);
    } else if (expected && !measured.some((m) => same(m.text, expected.text))) {
      const why = !field.shadowRoots?.length ? "no shadow tree" : "no drawn text node with this text";
      unmeasured.push(`${label}: "${expected.text}" not measured (${why})`);
    }
  }
  if (unmeasured.length) throw new Error(`field text not measured:\n${unmeasured.join("\n")}`);
  return { found, noted, measured: all };
}

/**
 * Screenshots for Gemini's visual review of the design changes in PR #67 and PR #69 (notice #71):
 * only the states and widths where something changed. Taken after the measurements, into the same
 * e2e-screenshots artifact as the other e2e files, named review-<screen>-<locale>-<width>.png.
 */
const REVIEW: Array<[string, AppLocale, number]> = [
  ["add item", "ar", 320], // 16px button padding on the phone; Save and Cancel side by side
  ["item, edit form", "ar", 320], // Cancel on a row of its own instead of a label breaking
  ["item, edit form", "en", 320],
  ["item, edit form", "en", 1280], // the Arabic name runs right-to-left on the English page
  ["wardrobe", "en", 1280], // Arabic on the English page drawn in IBM Plex Sans Arabic
  ["profile", "ar", 1280], // language and time zone one per row; hints about 75 characters wide
  ["profile", "en", 1280],
  ["profile", "ar", 320], // the longest time zone name chosen: the known limit below 400px
  ["profile", "en", 320],
  ["profile, delete account dialog", "en", 320], // the dialog's 16px sides on the phone
];

/** Measures the screen that is open now, at every width. */
async function check(screen: string, locale: AppLocale, extra?: (width: number) => Promise<void>) {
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
    await extra?.(width);
    const first = width === WIDTHS[0];
    const fields = await fieldText(first);
    const found = [...(await page.evaluate(measureText, MAX_CHARS)), ...fields.found, ...(await page.evaluate(measureOptions))];
    // The option probes are in the page now, so this also asks which font drew every option.
    if (first) found.push(...(await systemFonts()));
    await page.evaluate(removeOptionProbes);
    const real = found.filter((f) => !KNOWN(f, width));
    const noted = [...found.filter((f) => KNOWN(f, width)), ...fields.noted];
    for (const f of real) findings.push({ ...f, screen, locale, width });
    for (const f of noted) notes.push({ ...f, screen, locale, width });
    if (REVIEW.some(([sc, lo, w]) => sc === screen && lo === locale && w === width)) {
      await page.mouse.move(0, 0);
      await page.screenshot({ path: `${SHOTS}/review-${screen.replace(/[^a-z]+/g, "-")}-${locale}-${width}.png`, fullPage: true });
      reviewed.push(`${screen}|${locale}|${width}`);
    }
    checked.push(`${screen} ${locale} ${width}px: ${real.length ? `${real.length} finding(s)` : "ok"}${noted.length ? `, ${noted.length} note(s)` : ""}`);
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

async function open(path: string, heading: string) {
  await page.goto(`${WEB}${path}`);
  await page.getByRole("heading", { level: 1, name: heading }).waitFor();
}

test("the field checks find clipped text, clipped options and system fonts, and never skip a field", async () => {
  await open("/en/sign-in", en.auth.signInTitle);
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  await page.locator("main").evaluate((main) => {
    main.insertAdjacentHTML("beforeend", `
      <input id="t-narrow" class="input-field" style="width: 90px" placeholder="A placeholder far too long for this box">
      <select id="t-select" class="input-field" style="width: 120px"><option>Short</option><option>An option much too long to fit</option></select>
      <input id="t-long" class="input-field" style="width: 120px" value="A value someone typed that is long">
      <input id="t-font" class="input-field" style="font-family: monospace" value="drawn with a system font">`);
  });
  const { found, noted } = await fieldText(true);
  const options = await page.evaluate(measureOptions);
  await page.evaluate(removeOptionProbes);
  const has = (list: TextFinding[], kind: string, text: string) => list.some((f) => f.kind === kind && f.where.includes(text));
  assert.ok(has(found, "clipped", "#t-narrow placeholder"), JSON.stringify(found));
  assert.ok(has(options, "clipped", "An option much too long"), JSON.stringify(options));
  assert.ok(!has(options, "clipped", '"Short"'), JSON.stringify(options));
  assert.ok(has(found, "system-font", "#t-font"), JSON.stringify(found));
  assert.ok(has(noted, "clipped", "#t-long value") && !has(found, "clipped", "#t-long"), JSON.stringify({ found, noted }));
  // The page's own fields have none of these.
  assert.deepEqual(found.filter((f) => !f.where.includes("#t-")), []);

  // A visible field that shows text the check cannot measure fails, naming the field.
  await page.locator("main").evaluate((main) => {
    main.insertAdjacentHTML("beforeend", `<input id="t-zero" class="input-field" style="font-size: 0" value="cannot be measured">`);
  });
  await assert.rejects(fieldText(false), /text#t-zero: value "cannot be measured" is shown but could not be measured/);
  await page.locator("#t-zero").evaluate((el) => el.remove());

  // A date: every part it shows is measured, the separators too (Chromium draws month, day and
  // year as separate parts)...
  await page.locator("main").evaluate((main) => {
    main.insertAdjacentHTML("beforeend", `<input id="t-date" class="input-field" type="date" value="2025-03-12">`);
  });
  const partsOf = (r: Awaited<ReturnType<typeof fieldText>>) =>
    r.measured.filter((m) => m.field === "date#t-date" && m.part === "date").map((m) => m.text).sort();
  const date = await fieldText(false);
  assert.deepEqual(partsOf(date), ["/", "/", "03", "12", "2025"]);
  assert.deepEqual(date.found.filter((f) => f.where.startsWith("date#t-date")), []);
  // ...a part that is not shown is not counted (and not measured)...
  await page.locator("main").evaluate((main) => {
    main.insertAdjacentHTML("beforeend", `<style id="t-date-style">#t-date::-webkit-datetime-edit-year-field { display: none }</style>`);
  });
  assert.deepEqual(partsOf(await fieldText(false)), ["/", "/", "03", "12"]);
  // ...and a part that is shown but cannot be measured fails, naming the field and the part.
  await page.locator("#t-date-style").evaluate((el) => { el.textContent = "#t-date { font-size: 0 }"; });
  await assert.rejects(fieldText(false), (e: Error) => {
    for (const part of ["03", "12", "2025"]) assert.match(e.message, new RegExp(`date#t-date: date "${part}" is shown but could not be measured`));
    return true;
  });
  await page.locator("#t-date, #t-date-style").evaluateAll((els) => els.forEach((el) => el.remove()));

  // The time zone rule is the same for the option the field shows and for every option copy:
  // a long name cut at the side is known below 400px only; its font is still checked.
  await page.locator("main").evaluate((main) => {
    main.insertAdjacentHTML("beforeend", `
      <select id="timezone" class="input-field" dir="ltr" style="width: 200px; font-family: monospace">
        <option>UTC</option><option selected>America/North_Dakota/New_Salem</option>
      </select>`);
  });
  const zone = await fieldText(true);
  const zoneOptions = await page.evaluate(measureOptions);
  await page.evaluate(removeOptionProbes);
  const shownCut = zone.found.find((f) => f.where.startsWith("select#timezone shown option") && f.axis === "x");
  const copyCut = zoneOptions.find((f) => f.where.startsWith("select#timezone option \"America/North_Dakota/New_Salem"));
  assert.ok(shownCut && copyCut, JSON.stringify({ zone, zoneOptions }));
  for (const f of [shownCut, copyCut]) {
    assert.equal(KNOWN(f, 320), true, `known at 320px: ${f.where}`);
    assert.equal(KNOWN(f, 640), false, `not known at 640px: ${f.where}`);
  }
  const font = zone.found.find((f) => f.kind === "system-font" && f.where === "select#timezone");
  assert.ok(font && !KNOWN(font, 320), "a system font in the time zone field still fails");
  assert.equal(KNOWN({ ...shownCut, axis: "y" }, 320), false, "a cut above or below still fails");
  assert.equal(KNOWN({ ...shownCut, where: shownCut.where.replace("timezone", "account-locale") }, 320), false, "only the time zone field");
  await page.reload();
});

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
    // Empty, a field keeps the page's direction, so the placeholder starts at the page's edge.
    assert.equal(await page.getAttribute("#name", "dir"), null, `${locale}: empty name has no dir`);
    await check("add item", locale);
    await page.click("button[type=submit]");
    await page.locator("#name-error").getByText(t.common.required).waitFor();
    await check("add item with errors", locale);
    await open(`/${locale}${itemPath}`, ITEM_NAME);
    await check("item", locale);
    // The edit form, with a date and a price; the currency stays empty, so its placeholder shows.
    await page.getByRole("button", { name: t.itemPage.edit }).click();
    const edit = page.locator("form:has(#name)");
    await edit.waitFor();
    // The name follows its own direction, so on the English page its beginning is the part in view.
    assert.equal(await page.getAttribute("#name", "dir"), "rtl", `${locale}: Arabic name is right-to-left`);
    await page.fill("#purchaseDate", "2025-03-12");
    await page.fill("#price", "1250");
    const save = edit.getByRole("button", { name: t.itemPage.saveChanges });
    const cancel = edit.getByRole("button", { name: t.common.cancel });
    // At 480px and below the buttons have 16px side padding. They share a row when both fit; on
    // the narrowest phone "Cancel" moves to a row of its own, full width, instead of the labels
    // breaking (Ali, 2026-11-29). Each label stays on one line (measureText, "wrapped").
    const phoneButtons = async (width: number) => {
      const [a, b] = await Promise.all([save, cancel].map((l) => l.evaluate((el) => {
        const r = el.getBoundingClientRect();
        const row = el.parentElement!.getBoundingClientRect();
        return { top: Math.round(r.top), bottom: Math.round(r.bottom), width: Math.round(r.width), row: Math.round(row.width), padding: getComputedStyle(el).paddingInlineStart };
      })));
      assert.equal(a.padding, width <= 480 ? "16px" : "32px", `${locale} ${width}px: button padding`);
      if (a.top !== b.top) {
        assert.ok(b.top >= a.bottom, `${locale} ${width}px: cancel below save`);
        assert.ok(width <= 480 && a.width === a.row && b.width === b.row, `${locale} ${width}px: own rows are full width (${JSON.stringify([a, b])})`);
      }
    };
    await check("item, edit form", locale, phoneButtons);
    await page.fill("#name", "");
    await save.click();
    await page.locator("#name-error").getByText(t.common.required).waitFor();
    await check("item, edit form with errors", locale, phoneButtons);
    await cancel.click();
    await edit.waitFor({ state: "detached" });
    await page.getByRole("button", { name: t.itemPage.deleteItem }).click();
    await page.getByRole("dialog", { name: t.itemPage.deleteTitle }).waitFor();
    await check("item, delete dialog", locale);
    await page.keyboard.press("Escape");
    await open(`/${locale}/dashboard`, t.dashboard.title);
    await check("dashboard", locale);
    // The one jalabiya makes an outfit that lacks shoes (phase 3, part 3b).
    await open(`/${locale}/stylist`, t.stylist.title);
    await page.locator(".outfit-card").first().waitFor();
    await check("stylist", locale);
    // The market (phase 4, part 4b): the search page, and the form that offers the item for sale.
    await open(`/${locale}/market`, t.market.title);
    // Part 4e: a new account chooses its country first.
    const countryForm = page.getByRole("heading", { level: 2, name: t.market.countryTitle });
    const results = page.locator(".listing-grid").or(page.getByText(t.market.none));
    await countryForm.or(results).first().waitFor();
    if (await countryForm.isVisible()) {
      await check("market, country", locale);
      await page.selectOption("#country", "SS");
      await page.getByRole("button", { name: t.market.countrySave }).click();
    }
    await results.first().waitFor();
    await check("market", locale);
    await open(`/${locale}/market/sell/${itemPath.split("/").pop()}`, t.market.sellTitle);
    await check("market, sell form", locale);
    await page.fill("#price", "0");
    await page.getByRole("button", { name: t.market.send }).click();
    await page.locator("#price-error").getByText(t.market.priceError).waitFor();
    await check("market, sell form with errors", locale);
    await open(`/${locale}/market/mine`, t.market.mine);
    await page.getByText(t.market.mineNone).waitFor();
    await check("market, my listings", locale);
    // Part 4d: conversations and orders, still empty for this account.
    await open(`/${locale}/market/messages`, t.market.messages);
    await page.getByText(t.market.messagesNone).waitFor();
    await check("market, messages", locale);
    await open(`/${locale}/market/orders`, t.market.orders);
    await page.getByText(t.market.ordersNone).waitFor();
    await check("market, orders", locale);
    await open(`/${locale}/profile`, t.profile.title);
    // Language and time zone each take a full row (Ali, 2026-11-29).
    const fullRows = async () => {
      const [lang, zone] = await page.locator("#account-locale, #timezone").evaluateAll((els) => els.map((el) => {
        const r = el.getBoundingClientRect();
        return { top: Math.round(r.top), width: Math.round(r.width) };
      }));
      assert.ok(zone.top > lang.top && zone.width === lang.width, `${locale}: settings one per row ${JSON.stringify([lang, zone])}`);
    };
    // The longest time zone name, chosen (not saved): known below 400px, must fit from 400px up.
    await page.selectOption("#timezone", "America/North_Dakota/New_Salem");
    await check("profile", locale, fullRows);
    const zoneNotes = notes.filter((n) => n.screen === "profile" && n.locale === locale && n.where.startsWith("select#timezone shown option"));
    assert.deepEqual(zoneNotes.map((n) => n.width), [320], `${locale}: the chosen long time zone is a note at 320px only`);
    await page.getByRole("button", { name: t.profile.deleteAccount }).click();
    await page.getByRole("dialog", { name: t.profile.deleteAccountTitle }).waitFor();
    await check("profile, delete account dialog", locale);
    await page.keyboard.press("Escape");
  }
});

// Phase 4f: the admin panel, with an account in the server's DOLAB_ADMINS (.github/workflows/web.yml).
test("admin screens, both languages", async () => {
  await open("/ar/wardrobe", ar.wardrobe.title);
  await page.getByRole("navigation", { name: ar.nav.main }).getByRole("button", { name: ar.nav.signOut }).click();
  await page.waitForURL(/\/ar\/sign-in$/);
  await open("/ar/sign-up", ar.auth.signUpTitle);
  await page.fill("#email", ADMIN_EMAIL);
  await page.fill("#password", PASSWORD);
  await page.click("button[type=submit]");
  await page.getByText(ar.wardrobe.empty).waitFor();
  for (const locale of ["ar", "en"] as const) {
    const t = M[locale];
    await open(`/${locale}/admin`, t.admin.title);
    await page.locator(".stat-card").first().waitFor();
    await check("admin", locale);
    await open(`/${locale}/admin/users`, t.admin.users);
    await page.locator(".admin-user").first().waitFor();
    await check("admin, users", locale);
  }
});

test("heritage screens, both languages", async () => {
  for (const locale of ["ar", "en"] as const) {
    const t = M[locale];
    await open(`/${locale}/heritage`, t.heritage.title);
    await page.locator(".heritage-row").first().waitFor();
    await check("heritage", locale);
    await page.locator(".heritage-row").first().click();
    await page.locator(".heritage-dress").first().waitFor();
    await check("heritage, country", locale);
  }
});

test("no text problems on any screen", () => {
  writeFileSync(`${SHOTS}/typography.json`, JSON.stringify({ checked, findings, notes }, null, 2));
  console.log(checked.join("\n"));
  for (const f of notes) console.log(`NOTE ${f.screen} | ${f.locale} | ${f.width}px | ${f.where} | ${f.detail}`);
  for (const f of findings) console.log(`FINDING ${f.kind} | ${f.screen} | ${f.locale} | ${f.width}px | ${f.where} | ${f.detail}`);
  assert.ok(checked.length > 0, "nothing was checked");
  // Every review screenshot was taken (a renamed screen would otherwise drop it silently).
  assert.deepEqual(REVIEW.map(([sc, lo, w]) => `${sc}|${lo}|${w}`).filter((k) => !reviewed.includes(k)), [], "review screenshots missing");
  assert.equal(findings.length, 0, `${findings.length} text problem(s); see the lines above`);
});
