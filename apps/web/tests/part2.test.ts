import { test } from "node:test";
import assert from "node:assert/strict";
import { canWear, statusTargets } from "../lib/status.ts";
import { daysAgo, daysBetween, formatDay, formatPrice, itemRef, monthsBetween, todayIn } from "../lib/format.ts";
import { createApiClient } from "../lib/api/client.ts";
import { serverLifecycle } from "../lib/api/lifecycle.ts";
import { PROFILE_VERSION_CONFLICT, saveProfile } from "../lib/api/account.ts";
import { ApiError, codeFrom } from "../lib/api/errors.ts";
import { STALE_GENERATION, updateItem, undoWear, wearItem } from "../lib/api/items.ts";
import { fakeFetch, json } from "./fake-fetch.ts";

test("status targets mirror the server's transition table", () => {
  assert.deepEqual(statusTargets("available"), ["laundry", "repair", "stored", "lost"]);
  assert.deepEqual(statusTargets("laundry"), ["available", "repair", "stored", "lost"]);
  assert.deepEqual(statusTargets("lost"), ["available"]);
  assert.deepEqual(statusTargets("donated"), []);
  assert.deepEqual(statusTargets("for_sale"), []);
  assert.equal(canWear("available"), true);
  assert.equal(canWear("laundry"), false);
});

test("day arithmetic", () => {
  assert.equal(daysBetween("2026-11-01", "2026-11-22"), 21);
  assert.equal(monthsBetween("2026-03-23", "2026-11-22"), 7);
  assert.equal(monthsBetween("2026-03-22", "2026-11-22"), 8);
  assert.equal(monthsBetween("2026-12-01", "2026-11-22"), 0);
});

test("relative days, dates and prices in both languages", () => {
  const forms = { today: "today", yesterday: "yesterday",
    days: { zero: "{n} days ago", one: "{n} day ago", two: "{n} days ago", few: "{n} days ago", many: "{n} days ago", other: "{n} days ago" } };
  assert.equal(daysAgo("2026-11-22", "2026-11-22", forms, "en"), "today");
  assert.equal(daysAgo("2026-11-21", "2026-11-22", forms, "en"), "yesterday");
  assert.equal(daysAgo("2026-11-19", "2026-11-22", forms, "en"), "3 days ago");
  assert.equal(formatDay("2026-03-05", "en"), "March 5, 2026");
  assert.match(formatDay("2026-03-05", "ar"), /^5 مارس 2026$/);
  assert.match(formatPrice("45.50", "SDG", "en"), /SDG\s?45\.50/);
  assert.equal(itemRef("2f6c1a9e-0000-4000-8000-000000000000"), "DLB-2F6C1A");
});

const BASE = "https://api.dolab.test/v1";
const tokens = { get: () => "t", refresh: async () => null };

test("data lifecycle: export is a JSON file; deletions call the right endpoints", async () => {
  const f = fakeFetch([
    () => json(200, { user: { email: "a@b.co" }, items: [] }),
    () => json(204, null),
    () => json(204, null),
    () => json(204, null),
  ]);
  const life = serverLifecycle(createApiClient({ baseUrl: BASE, tokens, fetch: f.fn }));
  const file = await life.exportAccount();
  assert.equal(file.type, "application/json");
  assert.deepEqual(JSON.parse(await file.text()).user, { email: "a@b.co" });
  await life.clearProfile();
  await life.deleteItem("i 1");
  await life.deleteAccount();
  assert.deepEqual(f.sent.map((s) => `${s.method} ${s.url.replace(BASE, "")}`),
    ["GET /me/export", "DELETE /me/profile", "DELETE /items/i%201", "DELETE /me"]);
});

test("profile save sends every field; wear sends a day only when given", async () => {
  const f = fakeFetch([() => json(200, {}), () => json(200, {}), () => json(200, {}), () => json(200, {})]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await saveProfile(api, { height_cm: 180, weight_kg: null, usual_size: "M", body_shape: null, face_shape: null }, "0.4");
  assert.deepEqual(f.sent[0].body,
    { height_cm: 180, weight_kg: null, usual_size: "M", body_shape: null, face_shape: null, base_version: "0.4" });
  await wearItem(api, "x");
  await wearItem(api, "x", "2026-11-20");
  await undoWear(api, "x", "2026-11-20");
  assert.deepEqual(f.sent[1].body, {});
  assert.deepEqual(f.sent[2].body, { worn_on: "2026-11-20" });
  assert.deepEqual([f.sent[3].method, f.sent[3].url.replace(BASE, "")], ["DELETE", "/items/x/wear/2026-11-20"]);
});

test("a profile saved over a newer version is refused with its code", async () => {
  const f = fakeFetch([() => json(409, { detail: { code: "profile_version_conflict", version: "0.7" } })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await assert.rejects(
    saveProfile(api, { height_cm: 180, weight_kg: null, usual_size: null, body_shape: null, face_shape: null }, "0.4"),
    (e: unknown) => e instanceof ApiError && e.status === 409 && e.code === PROFILE_VERSION_CONFLICT,
  );
});

test("an error code is read only from an object detail", () => {
  assert.equal(codeFrom({ detail: { code: "x", version: "0.1" } }), "x");
  assert.equal(codeFrom({ detail: "email already registered" }), null);
  assert.equal(codeFrom({ detail: [{ msg: "bad" }] }), null);
  assert.equal(codeFrom({ detail: { code: 3 } }), null);
  assert.equal(codeFrom(null), null);
});

test("today follows the account's time zone", () => {
  const now = new Date("2026-11-22T22:30:00Z");
  assert.equal(todayIn("Africa/Khartoum", now), "2026-11-23");
  assert.equal(todayIn("America/New_York", now), "2026-11-22");
  assert.equal(todayIn("Not/AZone", now).length, 10);
});

test("an item change carries the version it was based on, and reads back what it replaced", async () => {
  const conflicts = [{ field: "name", server_value_replaced: "S", your_value: "P" }];
  const f = fakeFetch([() => json(200, { id: "x", version: "0.3", conflicts })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  const updated = await updateItem(api, "x", "0.1", { name: "P" });
  assert.deepEqual(f.sent[0].body, { name: "P", base_version: "0.1" });
  assert.equal(updated.version, "0.3");
  assert.deepEqual(updated.conflicts, conflicts);
});

test("an item change on a version from before a restore is refused with its code", async () => {
  const f = fakeFetch([() => json(409, { detail: { code: "stale_generation", version: "1.4" } })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await assert.rejects(
    updateItem(api, "x", "0.4", { status: "laundry" }),
    (e: unknown) => e instanceof ApiError && e.status === 409 && e.code === STALE_GENERATION,
  );
});
